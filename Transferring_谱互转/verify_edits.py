"""逐首修改金标的 ABC、简谱文本和独立 MusicXML 文件。_Edit each reference score in ABC, numbered text and standalone MusicXML."""

from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from audit import read_score, xml_value
from exchange import decode, encode, pack
from jianpu_xml import convert
from masters import schema_check
from native_trial import ROOT, abc_tool, dolce

PITCH = {
    "abc": re.compile(r"([\^_=]*)([A-Ga-g])([,']*)"),
    "123": re.compile(r"([#bn]*)([1-7])([,']*)"),
}
KINDS = ("pitch", "rest", "unpitched", "drum_instrument", "part_names", "measures")
LENGTHS = {Fraction(n, d) for n in (1, 3) for d in (1, 2, 4, 8)} | {
    Fraction(2),
    Fraction(4),
}


def score_value(path):
    return xml_value(ET.parse(path).getroot())


def groups(bar):
    events = []
    for note in bar.findall("note"):
        if note.find("chord") is None:
            events.append([])
        events[-1].append(note)
    return events


def select_edits(root):
    pitch_edit = rhythm_edit = None
    for pi, part in enumerate(root.findall("part"), 1):
        divisions = 1
        for mi, bar in enumerate(part.findall("measure"), 1):
            divisions = int(bar.findtext("attributes/divisions", str(divisions)))
            if bar.find("backup") is not None or bar.find("forward") is not None:
                continue
            events = groups(bar)
            if pitch_edit is None:
                seen = set()
                for gi in reversed(range(len(events))):
                    for ni in reversed(range(len(events[gi]))):
                        n = events[gi][ni]
                        p = n.find("pitch")
                        if p is None:
                            continue
                        step = p.findtext("step")
                        if (
                            step not in seen
                            and n.find("tie") is None
                            and n.find("grace") is None
                            and int(p.findtext("octave")) < 8
                        ):
                            pitch_edit = (pi, mi, gi, ni)
                            break
                        seen.add(step)
                    if pitch_edit:
                        break
            if rhythm_edit is None:
                for gi, (one, two) in enumerate(zip(events, events[1:])):
                    n1, n2 = one[0], two[0]
                    if any(
                        n.find("grace") is not None
                        or n.find("time-modification") is not None
                        for n in one + two
                    ):
                        continue
                    durations = [
                        Fraction(int(n.findtext("duration")), divisions)
                        for n in (n1, n2)
                    ]
                    if durations[0] != durations[1] and set(durations) <= LENGTHS:
                        rhythm_edit = (pi, mi, gi, *durations)
                        break
            if pitch_edit and rhythm_edit:
                return pitch_edit, rhythm_edit
    raise ValueError("No suitable edit pair in this golden score")


def bar_at(root, pi, mi):
    return root.findall("part")[pi - 1].findall("measure")[mi - 1]


def xml_write(tree, path):
    ET.indent(tree, space="  ")
    ET.ElementTree(tree).write(path, encoding="utf-8", xml_declaration=True)


def edit_expected(tree, pitch, rhythm):
    pi, mi, gi, ni = pitch
    note = groups(bar_at(tree, pi, mi))[gi][ni]
    octave = note.find("pitch/octave")
    octave.text = str(int(octave.text) + 1)
    pi, mi, gi, _, _ = rhythm
    one, two = groups(bar_at(tree, pi, mi))[gi : gi + 2]
    a, b = one[0].findtext("duration"), two[0].findtext("duration")
    for n in one:
        n.find("duration").text = b
    for n in two:
        n.find("duration").text = a


def raise_octave(token, fmt, member, alter):
    # 只在和弦内选音，避免误读时值数字。_Select inside the chord so ABC duration digits cannot be read as pitches.
    pattern = PITCH[fmt]
    body = token.split("]", 1)[0] if token.startswith("[") else token
    if token.startswith("("):
        body = body.split(":", 2)[2]
    prefix = token.index(body) if body else 0
    m = list(pattern.finditer(body))[member]
    acc, letter, marks = m.groups()
    if fmt == "abc":
        acc = "^" * alter if alter > 0 else "_" * (-alter) if alter < 0 else "="
    if "," in marks:
        marks = marks[1:]
    elif fmt == "abc" and letter.isupper():
        letter = letter.lower()
    else:
        marks += "'"
    return (
        token[: prefix + m.start()] + acc + letter + marks + token[prefix + m.end() :]
    )


def split_rhythm(token, fmt):
    if token.startswith("["):
        k = token.index("]") + 1
    elif token[0] in "0z":
        k = 1
    elif token.startswith("X@"):
        k = re.match(r"X@[A-G][0-9]", token).end()
    else:
        k = PITCH[fmt].match(token).end()
    length = token[k:]
    tie = "-" if fmt == "abc" else "~"
    suffix = tie if length.endswith(tie) else ""
    return token[:k], length[:-1] if suffix else length, suffix


def edit_text(source, output, fmt, pitch, rhythm, alter):
    rows = []
    changes = []
    for line in source.read_text().splitlines():
        if " % @bar " not in line:
            rows.append(line)
            continue
        music, address = line.split(" % @bar ")
        pi, mi = map(int, address.split("."))
        if (pi, mi) not in (pitch[:2], rhythm[:2]):
            rows.append(line)
            continue
        words = music.split()
        i = 0
        while words[i].startswith(("[M:", "[K:")):
            i += 1
        if (pi, mi) == pitch[:2]:
            pos = i + pitch[2]
            old = words[pos]
            words[pos] = raise_octave(old, fmt, pitch[3], alter)
            changes.append([address, "octave", old, words[pos]])
        if (pi, mi) == rhythm[:2]:
            pos = i + rhythm[2]
            orig = words[pos : pos + 2]
            a, b = [split_rhythm(t, fmt) for t in orig]
            words[pos : pos + 2] = [a[0] + b[1] + a[2], b[0] + a[1] + b[2]]
            changes.append(
                [address, "swap adjacent durations", orig, words[pos : pos + 2]]
            )
        rows.append(" ".join(words) + " % @bar " + address)
    assert len(changes) == 2
    output.write_text("\n".join(rows) + "\n")
    return changes


def verify_piece(source_dir):
    family, piece = source_dir.parts[-2:]
    dest = ROOT / "validated" / family / piece
    master = ROOT / "masters" / family / piece / "score.musicxml"
    tree = ET.parse(master).getroot()
    original = xml_value(tree)
    pitch, rhythm = select_edits(tree)
    pi, mi, gi, ni = pitch
    alter = int(groups(bar_at(tree, pi, mi))[gi][ni].findtext("pitch/alter", "0"))
    changed_bars = {pitch[:2], rhythm[:2]}
    result = {}
    with TemporaryDirectory(dir=dest, prefix=".edit-check-") as temporary:
        work = Path(temporary)
        numbered = dest / "numbered.musicxml"
        convert(master, numbered, True)
        schema_check(numbered)
        back = work / "staff.musicxml"
        convert(numbered, back, False)
        assert score_value(back) == original, (piece, "numbered round trip")
        # 在独立简谱文件里改八度并加歌词。_Change an octave and add lyrics in a standalone numbered score.
        num = ET.parse(numbered).getroot()
        expected = deepcopy(tree)
        for doc in (expected, num):
            n = groups(bar_at(doc, pi, mi))[gi][ni]
            o = n.find("pitch/octave")
            o.text = str(int(o.text) + 1)
            ET.SubElement(ET.SubElement(n, "lyric", number="1"), "text").text = "试"
        edited_numbered = work / "edited-numbered.musicxml"
        xml_write(num, edited_numbered)
        schema_check(edited_numbered)
        convert(edited_numbered, back, False)
        schema_check(back)
        assert score_value(back) == xml_value(expected), (
            piece,
            "single-file octave and lyric",
        )
        result["numbered_musicxml"] = {
            "schema_and_tree_equal": True,
            "octave_and_lyric_edit_exact": True,
            "jianpu_clefs": len(num.findall(".//clef/sign[.='jianpu']")),
        }
        expected = deepcopy(tree)
        edit_expected(expected, pitch, rhythm)
        xml_write(expected, work / "expected.musicxml")
        expected_events = read_score(work / "expected.musicxml")
        for fmt, other in (("abc", "123"), ("123", "abc")):
            # 从每个入口重新导出实际回读文件。_Re-export the file read back at each entry point.
            # 另一读取器已在 verify_trial.py 中解析同一组字节。_The other reader already parsed these bytes in verify_trial.py.
            crossed = work / ("cross-" + fmt)
            encode(dest / ("from_" + fmt + ".musicxml"), crossed)
            for name in ("score." + other, "notation.json"):
                assert (crossed / name).read_bytes() == (dest / name).read_bytes(), (
                    piece,
                    fmt,
                    name,
                )
            view = work / ("edited." + fmt)
            changes = edit_text(
                dest / ("score." + fmt), view, fmt, pitch, rhythm, alter
            )
            edited = work / ("edited-" + fmt + ".musicxml")
            decode(view, dest / "notation.json", edited)
            schema_check(edited)
            portable = dest / "portable" / ("score." + fmt)
            pack(dest / ("score." + fmt), dest / "notation.json", portable)
            # 各格式的独立读取器应从单文件读出同一份谱。_Independent native readers should recover the same score from the portable file.
            native = work / ("portable-native-" + fmt + ".musicxml")
            if fmt == "abc":
                abc_tool("abc2xml", [portable], native, work / "portable.log")
            else:
                dolce(portable, native, work / "portable.log")
            assert score_value(native) == score_value(
                dest / ("external_" + fmt + ".musicxml")
            ), (piece, fmt, "native portable reader")
            single = work / ("single-" + fmt + ".musicxml")
            decode(portable, None, single)
            assert score_value(single) == original, (piece, fmt, "portable round trip")
            edited_portable = work / ("portable-edited." + fmt)
            edit_text(portable, edited_portable, fmt, pitch, rhythm, alter)
            decode(edited_portable, None, single)
            assert score_value(single) == score_value(edited), (
                piece,
                fmt,
                "portable edited round trip",
            )
            actual_events = read_score(edited)
            for key in KINDS:
                assert actual_events[key] == expected_events[key], (
                    piece,
                    fmt,
                    key,
                    (actual_events[key] - expected_events[key]).most_common(2),
                )
            actual = ET.parse(edited).getroot()
            for p, part in enumerate(tree.findall("part"), 1):
                for m, bar in enumerate(part.findall("measure"), 1):
                    if (p, m) not in changed_bars:
                        assert xml_value(bar) == xml_value(bar_at(actual, p, m)), (
                            piece,
                            p,
                            m,
                        )
            encode(edited, crossed)
            end = work / ("edited-via-" + other + ".musicxml")
            decode(crossed / ("score." + other), crossed / "notation.json", end)
            schema_check(end)
            assert score_value(end) == xml_value(actual), (
                piece,
                fmt,
                "edits cross to " + other,
            )
            result[fmt] = {
                "no_edit_cross_projection_byte_equal": True,
                "edited_score_events_exact": True,
                "untouched_bars_xml_equal": True,
                "edited_cross_xml_equal": True,
                "edits": changes,
                "portable_original_and_edited_exact": True,
                "native_reads_portable_like_plain": True,
            }
            if piece == "首04":
                example = ROOT / "edit-example" / fmt
                example.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(view, example / view.name)
                shutil.copyfile(dest / "notation.json", example / "notation.json")
                shutil.copyfile(end, example / "edited.musicxml")
                shutil.copyfile(edited_portable, example / edited_portable.name)
        wrong = next(
            d
            for d in sorted((ROOT / "validated" / family).iterdir())
            if d.is_dir() and d != dest
        )
        try:
            decode(dest / "score.abc", wrong / "notation.json", work / "wrong.musicxml")
        except ValueError as exc:
            assert (
                "does not match" in str(exc) and not (work / "wrong.musicxml").exists()
            )
        else:
            raise AssertionError("An unrelated notation supplement was accepted")
        result["wrong_companion_rejected"] = True
    print(f"{family}/{piece} edits and cross-conversion passed", flush=True)
    return family + "/" + piece, result


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        result = dict(pool.map(verify_piece, sorted((ROOT / "sources").glob("*/*"))))
    (ROOT / "validated/edit_checks.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n"
    )
