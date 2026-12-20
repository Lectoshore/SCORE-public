"""从只读母谱生成五线谱与实音首调简谱。_Derive staff notation and concert-pitch movable-do jianpu from a read-only master.
保留音符映射供编辑使用。_Keep a note map for editing.
"""

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from engrave import distinguish_parts, project
from exchange import KEYS, STEPS, encode, get_pitch
from jianpu_xml import identification
from masters import schema_check
from staff_rests import short_rest, simplify_bar

BASSES = {
    "Acoustic Bass",
    "Fretless Bass",
    "Electric Bass finger",
    "Electric Bass pick",
}
GUITARS = {"Electric Guitar jazz", "Overdriven Guitar", "Distortion Guitar"}
DISPLAY_FIELD = "SCORES.display-of-sha256"
ABC_FIELD = "SCORES.source-abc-header"
NATURAL = dict(zip("CDEFGAB", (0, 2, 4, 5, 7, 9, 11)))
PLAIN = {
    "pitch",
    "duration",
    "tie",
    "voice",
    "type",
    "dot",
    "accidental",
    "stem",
    "staff",
    "beam",
    "notations",
}
BASS_PULSE = Fraction(3, 2)


def pitch_number(pitch):
    step, alter, octave = pitch
    return (octave + 1) * 12 + NATURAL[step] + alter


def read_bars(part):
    divisions, meter = 1, (4, 4)
    for bar in part.findall("measure"):
        divisions = int(bar.findtext("attributes/divisions", str(divisions)))
        time = bar.find("attributes/time")
        if time is not None:
            meter = (int(time.findtext("beats")), int(time.findtext("beat-type")))
        yield bar, divisions, meter


def plain_head(n):
    return (
        n.find("pitch") is not None
        and not n.attrib
        and all(c.tag in PLAIN for c in n)
        and all(c.tag == "tied" for c in n.findall("notations/*"))
    )


def pulse_candidates(part):
    """检查 6/8 拍的单声部。_Scan a single voice in 6/8 time.
    找出反复出现的延音尾部及紧随其后的三十二分休止。_Find recurring tie endings followed by a 32nd rest.
    """
    for bar, divisions, meter in read_bars(part):
        if meter != (6, 8) or any(
            bar.find(k) is not None
            for k in ("backup", "forward", "note/chord", "note/grace")
        ):
            continue
        children = list(bar)
        beat = Fraction()
        for i, n in enumerate(children):
            if n.tag != "note":
                continue
            at = beat
            beat += Fraction(int(n.findtext("duration")), divisions)
            if at % BASS_PULSE or i + 2 >= len(children):
                continue
            stop, gap = children[i + 1 : i + 3]
            if (
                stop.tag != "note"
                or gap.tag != "note"
                or not plain_head(n)
                or not plain_head(stop)
            ):
                continue
            if (
                gap.find("rest") is None
                or gap.attrib
                or any(
                    c.tag not in {"rest", "duration", "voice", "type", "staff"}
                    for c in gap
                )
            ):
                continue
            if [t.get("type") for t in n.findall("tie")] != ["start"] or [
                t.get("type") for t in stop.findall("tie")
            ] != ["stop"]:
                continue
            if (
                get_pitch(n) != get_pitch(stop)
                or len(
                    {
                        (x.findtext("voice", "1"), x.findtext("staff", "1"))
                        for x in (n, stop, gap)
                    }
                )
                != 1
            ):
                continue
            durations = tuple(
                Fraction(int(x.findtext("duration")), divisions) for x in (n, stop, gap)
            )
            if durations == (Fraction(1), Fraction(3, 8), Fraction(1, 8)):
                yield bar, n, stop, gap, divisions, at


def simplify_releases(part, origins=None):
    # 至少出现三次才视作演奏习惯。_Require three occurrences to infer a playing habit.
    # 记为附点四分音符，孤立休止照原样保留。_Write a dotted quarter and leave isolated rests intact.
    # 播放时用负 release 提前收音。_A negative release preserves the early cutoff in playback.
    candidates = list(pulse_candidates(part))
    if len(candidates) < 3:
        return []
    changes = []
    for bar, head, stop, gap, divisions, at in candidates:
        for child in list(head):
            if child.tag in {"tie", "notations", "beam", "dot"}:
                head.remove(child)
        typ = head.find("type")
        typ.text = "quarter"
        head.insert(list(head).index(typ) + 1, ET.Element("dot"))
        head.find("duration").text = str(int(BASS_PULSE * divisions))
        head.set("release", "-" + gap.findtext("duration"))
        changes.append(
            {
                "bar": bar.get("number"),
                "at_quarters": str(at),
                "pitch": get_pitch(head),
                "written_quarters": "3/2",
                "release_quarters": "-1/8",
            }
        )
        if origins is not None:
            origins[head] = origins[head] + origins[stop]
        bar.remove(stop)
        bar.remove(gap)
    return changes


def compound_beams(part):
    changed = 0
    for bar, divisions, meter in read_bars(part):
        if meter != (6, 8) or any(
            bar.find(tag) is not None
            for tag in (
                "backup",
                "forward",
                "note/chord",
                "note/time-modification",
                "note/grace",
            )
        ):
            continue
        notes = bar.findall("note")
        if any(
            n.findtext("type") not in {"eighth", "quarter", "half", "whole"}
            for n in notes
        ):
            continue
        beat = Fraction()
        groups = {}
        for n in notes:
            d = Fraction(int(n.findtext("duration")), divisions)
            if (
                n.find("pitch") is not None
                and n.findtext("type") == "eighth"
                and d == Fraction(1, 2)
            ):
                onset = beat // BASS_PULSE
                groups.setdefault(onset, []).append((beat, n))
            beat += d
        for group in groups.values():
            if len(group) < 2 or any(
                b - a != Fraction(1, 2) for (a, _), (b, _) in zip(group, group[1:])
            ):
                continue
            for idx, (_, n) in enumerate(group):
                value = (
                    "begin"
                    if idx == 0
                    else "end"
                    if idx == len(group) - 1
                    else "continue"
                )
                if [(b.get("number", "1"), b.text) for b in n.findall("beam")] == [
                    ("1", value)
                ]:
                    continue
                for b in n.findall("beam"):
                    n.remove(b)
                beam = ET.Element("beam", number="1")
                beam.text = value
                where = next(
                    (
                        j
                        for j, c in enumerate(n)
                        if c.tag in {"notations", "lyric", "play", "listen"}
                    ),
                    len(n),
                )
                n.insert(where, beam)
                changed += 1
    return changed


def instrument_octave(part, name):
    if name not in BASSES | GUITARS:
        return False
    if (
        part.find(".//transpose") is not None
        or part.find(".//clef/clef-octave-change") is not None
    ):
        return False
    attrs = part.find("measure/attributes")
    if attrs is None or not part.findall(".//pitch"):
        return False
    # 记谱升八度，播放用 transpose 还原实音。_Write an octave higher and use transpose for playback.
    # 谱号不再加八度，避免重复移调。_Leave the clef unshifted to avoid a second octave shift.
    for clef in part.findall(".//clef"):
        clef.find("sign").text = "F" if name in BASSES else "G"
        clef.find("line").text = "4" if name in BASSES else "2"
    for p in part.findall(".//pitch"):
        o = p.find("octave")
        o.text = str(int(o.text) + 1)
    transp = ET.Element("transpose")
    for tag, value in (("diatonic", "0"), ("chromatic", "0"), ("octave-change", "-1")):
        ET.SubElement(transp, tag).text = value
    pos = next(
        (i for i, c in enumerate(attrs) if c.tag in {"directive", "measure-style"}),
        len(attrs),
    )
    attrs.insert(pos, transp)
    return True


def concert_pitch(p, diatonic, chromatic, octaves):
    step, alter, octave = p
    new_octave, letter = divmod(
        octave * 7 + STEPS.index(step) + diatonic + 7 * octaves, 7
    )
    new_step = STEPS[letter]
    new_alter = (
        pitch_number((step, alter, octave))
        + chromatic
        + 12 * octaves
        - pitch_number((new_step, 0, new_octave))
    )
    return new_step, new_alter, new_octave


def concert_key(fifths, interval):
    tonic = KEYS[fifths + 7]
    step, alter, _ = concert_pitch(
        (tonic[0], tonic.count("#") - tonic.count("b"), 4), *interval
    )
    spelling = step + "#" * max(0, alter) + "b" * max(0, -alter)
    if spelling not in KEYS:
        raise ValueError(f"Concert key {spelling} needs an explicit enharmonic choice")
    return KEYS.index(spelling) - 7


def concert_numbered(staff, work):
    """在副本上同步换算调号与音高。_Convert keys and pitches together on a copy.
    简谱级数和八度点须对应实音。_Jianpu degrees and octave dots must reflect concert pitch.
    """
    tree = deepcopy(staff)
    for part in tree.findall("part"):
        interval = (0, 0, 0)
        written_key = None
        for bar in part.findall("measure"):
            for child in bar:
                if child.tag == "attributes":
                    t = child.find("transpose")
                    next_interval = interval
                    if t is not None:
                        chromatic = int(t.findtext("chromatic"))
                        if t.find("double") is not None or (
                            chromatic and t.find("diatonic") is None
                        ):
                            raise ValueError(
                                "Numbered concert view needs an unambiguous written transposition"
                            )
                        next_interval = (
                            int(t.findtext("diatonic", "0")),
                            chromatic,
                            int(t.findtext("octave-change", "0")),
                        )
                        child.remove(t)
                    k = child.find("key")
                    if k is not None:
                        written_key = deepcopy(k)
                    elif written_key is not None and interval != next_interval:
                        # 乐器移调变化可改变实音调。_Instrument transposition can change the concert key.
                        # 此时记谱调号可能不变。_The written key may stay the same.
                        k = deepcopy(written_key)
                        child.insert(1 if child.find("divisions") is not None else 0, k)
                    interval = next_interval
                    if k is not None:
                        k.find("fifths").text = str(
                            concert_key(int(written_key.findtext("fifths")), interval)
                        )
                    for clef in child.findall("clef"):
                        octaves = clef.find("clef-octave-change")
                        if octaves is not None:
                            clef.remove(octaves)
                elif child.tag == "note" and child.find("pitch") is not None:
                    if written_key is None:
                        raise ValueError(
                            "Declare the source key before emitting movable-do notation"
                        )
                    p = child.find("pitch")
                    step, alter, octave = concert_pitch(get_pitch(child), *interval)
                    p.find("step").text = step
                    p.find("octave").text = str(octave)
                    a = p.find("alter")
                    if a is None and alter:
                        a = ET.Element("alter")
                        p.insert(1, a)
                    if a is not None:
                        a.text = str(alter)
    intermediate = work / "concert.musicxml"
    ET.ElementTree(tree).write(intermediate, xml_declaration=True, encoding="utf-8")
    encode(intermediate, work / "text")
    rows = (work / "text/score.123").read_text().splitlines()
    lines = [
        line.split(" % @bar ")[0] for line in rows if not line.startswith("% SCORES ")
    ]
    candidate = work / "numbered.123"
    candidate.write_text("\n".join(lines) + "\n")
    return candidate


def layout_optical_credits(doc):
    """MuseScore 导入未分类署名时保留 OCR 页眉分行。_Keep OCR header rows separate in MuseScore for untyped credits."""
    if not any(
        (n.text or "").startswith("Audiveris ")
        for n in doc.findall("identification/encoding/software")
    ):
        return
    page = doc.find("defaults/page-layout")
    system_top = doc.findtext("part/measure/print/system-layout/top-system-distance")
    if page is None or not system_top:
        return
    try:
        center = float(page.findtext("page-width")) / 2
        first_staff = (
            float(page.findtext("page-height"))
            - float(page.findtext("page-margins/top-margin", "0"))
            - float(system_top)
        )
        lines = []
        for credit in doc.findall("credit"):
            words = credit.find("credit-words")
            if (
                credit.get("page", "1") == "1"
                and len(credit) == 1
                and words is not None
                and words.text
                and float(words.get("default-y", "0")) > first_staff
            ):
                lines.append(
                    (
                        float(words.get("default-y")),
                        float(words.get("default-x", "0")),
                        credit,
                        words,
                    )
                )
    except (ValueError, TypeError):
        return
    titles = {doc.findtext("movement-title"), doc.findtext("work/work-title")}
    names = {c.text for c in doc.findall("identification/creator")}
    main = next((line for line in lines if line[3].text.strip() in titles), None)
    if (
        main is None
        or sum(line is not main and line[3].text.strip() not in names for line in lines)
        < 2
    ):
        return
    # 导入器会把未分类的次要署名放在同一副标题位。_The importer puts untyped secondary credits in one subtitle slot.
    # 显式换行保留全部文字和词曲作者署名。_Use line breaks to keep all text, including lyricist and composer credits.
    others = sorted(
        (line for line in lines if line is not main),
        key=lambda line: (-line[0], line[1]),
    )
    extra = others[0]
    extra[3].text = "\n".join(line[3].text.strip() for line in others)
    for _, _, credit, _ in others[1:]:
        doc.remove(credit)
    for entry, role in ((main, "title"), (extra, "subtitle")):
        kind = ET.Element("credit-type")
        kind.text = role
        entry[2].insert(0, kind)
        entry[3].attrib.update(
            {"justify": "center", "valign": "top", "default-x": str(center)}
        )


def derive(source, output, numbered=None, *, note_sources=None, voice_mode="auto"):
    if voice_mode not in {"auto", "separate"}:
        raise ValueError("请选择自动声部或上下分声部。")
    if source.resolve() == output.resolve():
        raise ValueError("展示谱与后端母谱需要不同的输出路径")
    if numbered is not None and numbered.resolve() in {
        source.resolve(),
        output.resolve(),
    }:
        raise ValueError("简谱展示文件需要独立的输出路径")
    doc = ET.parse(source).getroot()
    if doc.find(f".//miscellaneous-field[@name='{DISPLAY_FIELD}']") is not None:
        raise ValueError("此输入已是展示谱，请从后端母谱重新派生")
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    # 映射按母谱原始音序编号。_Number the map entries in the master’s original note order.
    # 排版可能合并、拆分或重排音符。_Layout can merge, split, or reorder notes.
    # 编辑时通过映射定位原音。_Map display indices back to the master before editing.
    origins = (
        {n: [i] for i, n in enumerate(doc.iter("note"))}
        if note_sources is not None
        else None
    )
    generated = doc.find(f".//miscellaneous-field[@name='{ABC_FIELD}']") is not None
    if generated:
        # MIDI 用整数微秒表示每拍时长。_MIDI stores integer microseconds per quarter note.
        # 仅舍入印刷速度。_Round only the printed tempo.
        # 播放保留 sound 的原始 tempo。_Use the original sound tempo for playback.
        for mark in doc.findall(".//metronome/per-minute"):
            try:
                mark.text = f"{float(mark.text):.2f}".rstrip("0").rstrip(".")
            except (TypeError, ValueError):
                pass
    result = {
        "source_sha256": source_hash,
        "source_is_canonical_abc": generated,
        "parts": [],
    }
    for part in doc.findall("part"):
        ident = part.get("id")
        definition = doc.find(f"part-list/score-part[@id='{ident}']")
        name = definition.findtext("part-name", "")
        report = {"id": ident, "name": name}
        if generated:
            report["merged_pulses"] = simplify_releases(part, origins)
            report["rebeamed_notes"] = compound_beams(part)
            report["octave_written_up"] = instrument_octave(part, name)
            if name == "Flute":
                outside = [
                    pitch_number(get_pitch(n))
                    for n in part.iter("note")
                    if n.find("pitch") is not None
                    and not 59 <= pitch_number(get_pitch(n)) <= 98
                ]
                if outside:
                    report["range_review"] = {
                        "instrument": "concert flute",
                        "out_of_range_notes": len(outside),
                        "outside_midi_range": [min(outside), max(outside)],
                        "reference_range": [59, 98],
                    }
        result["parts"].append(report)
    misc = doc.find("identification/miscellaneous")
    if misc is None:
        misc = ET.SubElement(identification(doc), "miscellaneous")
    ET.SubElement(misc, "miscellaneous-field", name=DISPLAY_FIELD).text = source_hash
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(doc, space="  ")
    with TemporaryDirectory(dir=output.parent) as tmp:
        # 先从实音生成简谱。_Generate jianpu from concert pitch first.
        # 只对五线谱分谱表、分声部和重排休止。_Split staves and voices and regroup rests only in staff notation.
        text = concert_numbered(doc, Path(tmp)) if numbered is not None else None
        layout_optical_credits(doc)
        for part, details in zip(doc.findall("part"), result["parts"], strict=True):
            details["short_rests_before"] = sum(
                short_rest(n) for n in part.iter("note")
            )
            definition = doc.find(f"part-list/score-part[@id='{part.get('id')}']")
            details["engraved_voices"] = generated and project(
                part, definition, origins, separate=voice_mode == "separate"
            )
            details["staff_rest_changes"] = []
            if not details["engraved_voices"]:
                details["staff_rest_changes"] = [
                    change
                    for bar, divisions, meter in read_bars(part)
                    for change in simplify_bar(bar, divisions, meter, origins)
                ]
            details["short_rests_after"] = sum(short_rest(n) for n in part.iter("note"))
        if generated:
            distinguish_parts(doc)
        candidate = Path(tmp) / "display.musicxml"
        ET.indent(doc, space="  ")
        ET.ElementTree(doc).write(candidate, xml_declaration=True, encoding="utf-8")
        schema_check(candidate)
        if text is not None:
            numbered.parent.mkdir(parents=True, exist_ok=True)
            text.replace(numbered)
        candidate.replace(output)
        if note_sources is not None:
            note_sources[:] = [origins[n] for n in doc.iter("note")]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--numbered", type=Path, help="可选，输出实际发音调的前端简谱")
    parser.add_argument("--voices", choices=("auto", "separate"), default="auto")
    args = parser.parse_args()
    res = derive(args.source, args.output, args.numbered, voice_mode=args.voices)
    if args.report:
        args.report.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
