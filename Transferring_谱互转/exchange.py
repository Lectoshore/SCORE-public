"""在 MusicXML、ABC 和 Dolce .123 间交换可编辑谱。_Exchange editable scores between MusicXML, ABC, and Dolce .123.

正文提供音高、时值、休止、和弦和打击乐谱位。_The score text gives pitches, durations, rests, chords, and drum positions.
补充数据保存正文无法表达的排版与乐器信息。_The supplement stores layout and instrument details the text cannot express.
改声部数或小节结构时先编辑 MusicXML 母谱。_Edit the MusicXML master first to change voice counts or bar structure.
"""

import argparse
import base64
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zlib
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile

STEPS = "CDEFGAB"
KEYS = [
    "Cb",
    "Gb",
    "Db",
    "Ab",
    "Eb",
    "Bb",
    "F",
    "C",
    "G",
    "D",
    "A",
    "E",
    "B",
    "F#",
    "C#",
]
TYPES = {
    "maxima": 32,
    "long": 16,
    "breve": 8,
    "whole": 4,
    "half": 2,
    "quarter": 1,
    **{
        name: Fraction(1, 2**i)
        for i, name in enumerate(
            ("eighth", "16th", "32nd", "64th", "128th", "256th", "512th", "1024th"), 1
        )
    },
}
ABC_PITCH = re.compile(r"([\^_=]*)([A-Ga-g])([,']*)(-?)")
JP_PITCH = re.compile(r"([#bn]*)([1-7])([,']*)(~?)")
DRUM = re.compile(r"X@([A-G])([0-9])(~?)")
SHAPES = {}
for bars in range(0, 9):
    for dots in range(0, 4):
        ratio = Fraction(2) - Fraction(1, 2**dots)
        SHAPES.setdefault(ratio / 2**bars, "_" * bars + "." * dots)
for beats in range(2, 17):
    SHAPES.setdefault(Fraction(beats), "-" * (beats - 1))


def compact(node):
    node = deepcopy(node)
    for child in node.iter():
        child.tail = None
        if child.text is not None and not child.text.strip():
            child.text = None
    return ET.tostring(node, encoding="unicode")


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def signed_marks(value, up, down):
    return up * value if value >= 0 else down * -value


def key_alter(step, fifths):
    return int(step in "FCGDAEB"[: max(0, fifths)]) - int(
        step in "BEADGCF"[: max(0, -fifths)]
    )


def get_pitch(note):
    elem = note.find("pitch")
    if elem is not None:
        return (
            elem.findtext("step"),
            int(elem.findtext("alter", "0")),
            int(elem.findtext("octave")),
        )
    elem = note.find("unpitched")
    if elem is not None:
        return (
            elem.findtext("display-step"),
            None,
            int(elem.findtext("display-octave")),
        )
    if note.find("rest") is not None:
        return None
    raise ValueError("Note has no pitch, unpitched or rest element")


def printable(pitch, fmt, key, carry, drums):
    if pitch is None:
        return "z" if fmt == "abc" else "0"
    step, alter, octave = pitch
    if alter is None:
        if fmt == "123":
            return f"X@{step}{drums.get((step, octave), octave)}"
        # ABC 用记谱音高表示打击乐器。_ABC identifies percussion by written pitch.
        # 升降记号可区分同一谱位上的乐器。_Accidentals distinguish instruments at the same staff position.
        alter = carry.pop("drum-alter", 0)
    if fmt == "abc":
        # 明写半音变化记号。_Write chromatic alterations explicitly.
        # 各 ABC 阅读器对延音后续音的记号延续规则不同。_ABC readers differ on whether tied notes update the accidental state.
        old = carry.get((step, octave), key_alter(step, key))
        if alter or carry.get("percussion") or carry.get("overlay"):
            old = None
        sign = "" if old == alter else (signed_marks(alter, "^", "_") or "=")
        carry[step, octave] = alter
        return sign + (
            step.lower() + "'" * (octave - 5)
            if octave >= 5
            else step + "," * (4 - octave)
        )
    tonic = (4 * key) % 7
    octave_delta, degree = divmod(7 * octave + STEPS.index(step) - tonic, 7)
    relative = alter - key_alter(step, key)
    old = carry.get(degree, 0)
    if carry.get("overlay") or relative:
        old = None
    sign = "" if relative == old else (signed_marks(relative, "#", "b") or "n")
    carry[degree] = relative
    return (
        sign
        + str(degree + 1)
        + signed_marks(octave_delta - 4 + int(tonic == 6), "'", ",")
    )


def decode_pitch(match, fmt, key, carry, drums, percussion=False):
    if match.re is DRUM:
        step, octv, tie = match.groups()
        return (step, None, drums.get((step, int(octv)), int(octv))), bool(tie)
    acc, value, marks, tie = match.groups()
    shift = marks.count("'") - marks.count(",")
    if fmt == "abc":
        octave = 4 + int(value.islower()) + shift
        step = value.upper()
        if acc:
            carry[step, octave] = acc.count("^") - acc.count("_")
        alter = carry.get((step, octave), key_alter(step, key))
        return (step, alter, octave), bool(tie)
    tonic = (key * 4) % 7
    degree = int(value) - 1
    wrap, idx = divmod(tonic + degree, 7)
    if acc:
        carry[degree] = acc.count("#") - acc.count("b")
    step = STEPS[idx]
    return (
        step,
        key_alter(step, key) + carry.get(degree, 0),
        4 + shift + wrap - int(tonic == 6),
    ), bool(tie)


def abc_duration(length):
    if length == 1:
        return ""
    if length.denominator == 1:
        return str(length.numerator)
    return (
        f"{length.numerator}/{length.denominator}"
        if length.numerator > 1
        else f"/{length.denominator}"
    )


def parse_length(s, fmt):
    if fmt == "abc":
        return Fraction(("1" + s) if s.startswith("/") else s or "1")
    if not re.fullmatch(r"(?:_*\.{0,3}|-*)", s):
        raise ValueError(f"Unsupported numbered rhythm {s!r}")
    if "-" in s:
        return Fraction(1 + len(s))
    return (2 - Fraction(1, 2 ** s.count("."))) / 2 ** s.count("_")


def written_length(note):
    typ = note.findtext("type")
    return (
        Fraction(TYPES[typ]) * (2 - Fraction(1, 2 ** len(note.findall("dot"))))
        if typ in TYPES
        else None
    )


def note_token(notes, fmt, key, division, carry, drums, instruments, shift):
    pitches = []
    for n in notes:
        p = get_pitch(n)
        if p and p[1] is not None:
            p = (p[0], p[1], p[2] - shift)
        if fmt == "abc" and p and p[1] is None:
            inst = n.find("instrument")
            midi = instruments.get(inst.get("id") if inst is not None else None)
            natural = 12 * (p[2] + 1) + (0, 2, 4, 5, 7, 9, 11)[STEPS.index(p[0])]
            carry["drum-alter"] = (
                midi - natural if midi is not None and abs(midi - natural) <= 2 else 0
            )
        pitches.append(printable(p, fmt, key, carry, drums))
    tie = "-" if fmt == "abc" else "~"
    starts = [n.find("tie[@type='start']") is not None for n in notes]
    if len(pitches) > 1:
        labels = [p + (tie if start else "") for p, start in zip(pitches, starts)]
        # Dolce 的节奏和弦不支持单音延音线。_Dolce rhythm chords cannot tie individual notes.
        if fmt == "123" and pitches[0].startswith("X@"):
            labels = pitches
        body = "[" + "".join(labels) + "]"
        suffix = ""
    else:
        body, suffix = pitches[0], (tie if starts[0] else "")
    first = notes[0]
    if first.find("grace") is not None:
        return "{" + body + "}"
    length = Fraction(int(first.findtext("duration")), division)
    written = written_length(first)
    if fmt == "abc":
        return body + abc_duration(length) + suffix
    if length in SHAPES:
        return body + SHAPES[length] + suffix
    base = written if written in SHAPES else Fraction(1)
    scale = length / base
    return (
        f"({scale.denominator}:{scale.numerator}:" + body + SHAPES[base] + suffix + ")"
    )


def read_token(token, fmt, key, carry, inverse_drums, is_drum):
    grace = token.startswith("{") and token.endswith("}")
    if grace:
        token = token[1:-1]
    ratio = Fraction(1)
    if fmt == "123" and token.startswith("("):
        match = re.fullmatch(r"\((\d+):(\d+):(.+)\)", token)
        if not match:
            raise ValueError(f"Unsupported tuplet {token}")
        ratio = Fraction(int(match[2]), int(match[1]))
        token = match[3]
    chord = token.startswith("[")
    if chord:
        end = token.index("]")
        body, length = token[1:end], token[end + 1 :]
    else:
        body, length = token, None
    pitches, ties = [], []
    while body:
        if body.startswith("z" if fmt == "abc" else "0"):
            head, tie, used = None, False, 1
        else:
            pattern = (
                ABC_PITCH
                if fmt == "abc"
                else (DRUM if body.startswith("X@") else JP_PITCH)
            )
            match = pattern.match(body)
            if not match:
                raise ValueError(f"Unknown {fmt} note in {token!r}")
            head, tie = decode_pitch(match, fmt, key, carry, inverse_drums, is_drum)
            used = match.end()
        pitches.append(head)
        ties.append(tie)
        body = body[used:]
        if not chord:
            length = body
            if length.endswith("-" if fmt == "abc" else "~"):
                length = length[:-1]
                ties[-1] = True
            break
    duration = Fraction(0) if grace else ratio * parse_length(length, fmt)
    return pitches, ties, duration


class Table:
    def __init__(self):
        self.index = {}

    def intern(self, item):
        return self.index.setdefault(item, len(self.index))


@lru_cache(maxsize=2048)
def rhythm_stamp(length):
    # 仅用于判断是否保留原谱的音符类型和符杠。_Use this only to decide whether to keep the original note type and beams.
    return digest(str(length))[:16]


def strip_note(note, division):
    """抽取可复用的记谱模板。_Extract a reusable notation template.
    清空音高和时值以保留正文修改。_Clear pitch and duration so the reader preserves edits to the text.
    """
    item = deepcopy(note)
    p = item.find("pitch")
    if p is not None:
        explicit = p.find("alter") is not None
        p.clear()
        if explicit:
            p.set("explicit-alter", "1")
        if note.find("tie") is not None:
            p.set("tie-pitch-check", digest(str(get_pitch(note)))[:16])
    p = item.find("unpitched")
    if p is not None:
        step = p.findtext("display-step")
        octave = p.findtext("display-octave")
        p.clear()
        p.set("position-check", digest(step + octave)[:16])
    d = item.find("duration")
    if d is not None:
        stamp = rhythm_stamp(Fraction(int(d.text), division))
        d.text = None
        d.set("shape", stamp)
    return compact(item)


def drum_remap(part):
    occupied = defaultdict(set)
    for p in part.iter("unpitched"):
        occupied[p.findtext("display-step")].add(int(p.findtext("display-octave")))
    forward = {}
    for step, used in occupied.items():
        for octave in sorted(n for n in used if not 0 <= n <= 9):
            legal = min(
                (n for n in range(10) if n not in used), key=lambda n: abs(n - octave)
            )
            used.add(legal)
            forward[step, octave] = legal
    return forward


MINOR_KEYS = "Abm Ebm Bbm Fm Cm Gm Dm Am Em Bm F#m C#m G#m D#m A#m".split()


def key_field(fifths, mode, fmt):
    if mode == "minor":
        # Dolce 0.9 会漏读 G#m、D#m、A#m 的升号。_Dolce 0.9 reads G#m, D#m, and A#m without sharps.
        # 简谱标关系大调以保留级数与八度。_Use the relative major in jianpu to preserve degrees and octaves.
        # 回读时从补充数据还原小调。_Restore the minor key from the supplement on import.
        if fmt == "123" and fifths >= 5:
            return "1=" + KEYS[fifths + 7]
        return MINOR_KEYS[fifths + 7]
    return ("" if fmt == "abc" else "1=") + KEYS[fifths + 7]


def settings(attrs, key, mode, meter):
    k = attrs.find("key")
    if k is not None:
        key = int(k.findtext("fifths"))
        mode = k.findtext("mode", "major")
        if mode not in {"major", "minor"} or not -7 <= key <= 7:
            raise ValueError("Unsupported key signature in the text exchange")
    t = attrs.find("time")
    if t is not None:
        meter = f"{t.findtext('beats')}/{t.findtext('beat-type')}"
    return key, mode, meter


def octave_transposition(node):
    """返回整条分谱确定的八度移调量，否则返回 None。_Return the common octave shift for the part, or None if ambiguous."""
    if node.get("number") is not None or node.find("double") is not None:
        return None
    semitones = int(node.findtext("chromatic", "0"))
    octaves, remainder = divmod(semitones, 12)
    steps = int(node.findtext("diatonic", str(octaves * 7)))
    if remainder or steps != 7 * octaves:
        return None
    return octaves + int(node.findtext("octave-change", "0"))


def encode(source, dest):
    doc = ET.parse(source).getroot()
    if doc.tag != "score-partwise":
        raise ValueError("Expected partwise MusicXML")
    dest.mkdir(parents=True, exist_ok=True)
    head = deepcopy(doc)
    for child in head.findall("part"):
        head.remove(child)
    templates, extras = Table(), Table()
    supplement = {"version": 1, "header": compact(head), "parts": []}
    first = doc.find("part/measure/attributes")
    if doc.find(".//pitch") is not None and (
        first is None or first.find("key/fifths") is None
    ):
        raise ValueError("需要明确起始调号才能导出首调简谱，请先在母谱中核实调号")
    key0, mode0, meter0 = (
        settings(first, 0, "major", "4/4") if first is not None else (0, "major", "4/4")
    )
    title = (
        doc.findtext("movement-title") or doc.findtext("work/work-title") or "Untitled"
    )
    tempo = doc.find(".//metronome")
    lines = {}
    controls = {}
    edition = digest(compact(doc))
    for fmt in ("abc", "123"):
        header = [
            "%abc-2.1" if fmt == "abc" else "%123-1.0",
            "X:1",
            "T:" + title,
            "M:" + meter0,
        ]
        if fmt == "abc":
            header.extend(["I:propagate-accidentals octave", "L:1/4"])
        if tempo is not None and tempo.findtext("beat-unit") == "quarter":
            header.append("Q:1/4=" + tempo.findtext("per-minute"))
        for credit in doc.findall("identification/creator[@type='composer']"):
            if credit.text:
                header.append("C:" + credit.text)
        archived_header = doc.findtext(
            "identification/miscellaneous/miscellaneous-field[@name='SCORES.source-abc-header']",
            "",
        )
        header.extend(
            line
            for line in archived_header.splitlines()
            if line.startswith("%") and not line.startswith("%%")
        )
        header.insert(1, "% SCORES edition " + edition)
        header.append("K:" + key_field(key0, mode0, fmt))
        lines[fmt] = header
        controls[fmt] = list(header)
    for pi, part in enumerate(doc.findall("part"), 1):
        partdef = head.find(f"./part-list/score-part[@id='{part.get('id')}']")
        label = partdef.findtext("part-name", "").replace('"', "'")
        clef = part.find("measure/attributes/clef")
        sign = clef.findtext("sign") if clef is not None else "G"
        clefname = {"G": "treble", "F": "bass", "percussion": "perc", "C": "alto"}.get(
            sign, "treble"
        )
        shift = int(clef.findtext("clef-octave-change", "0")) if clef is not None else 0
        instruments = {
            i.get("id"): int(i.findtext("midi-unpitched")) - 1
            for i in partdef.findall("midi-instrument")
            if i.find("midi-unpitched") is not None
        }
        drums = drum_remap(part)
        part_info = {
            "attrs": part.attrib,
            "drum_positions": [[s, o, v] for (s, o), v in drums.items()],
            "bars": [],
        }
        intervals = [
            octave_transposition(t)
            for t in part.findall("measure/attributes/transpose")
        ]
        # 仅当分谱全程按整八度移调时用第 2 版实音八度。_Use v2 concert octaves only if every transposition spans whole octaves.
        # 旧版仍按谱号还原。_Earlier versions still derive the octave from the clef.
        concert_octaves = None not in intervals and any(intervals)
        if concert_octaves:
            part_info["numbered_concert_octaves"] = True
            supplement["version"] = 2
        sounding_octaves = 0
        supplement["parts"].append(part_info)
        for fmt in lines:
            # 八度点已体现移调时，谱号不再移调。_Skip the clef shift if octave dots already encode it.
            clef_field = clefname + {1: "+8", -1: "-8"}.get(shift, "")
            if fmt == "123" and concert_octaves:
                clef_field = clefname
            header = f'V:{pi} clef={clef_field} name="{label}"'
            lines[fmt].append(header)
            controls[fmt].append(header)
            if fmt == "abc" and instruments:
                maps = set()
                for n in part.iter("note"):
                    hit = get_pitch(n)
                    if not hit or hit[1] is not None:
                        continue
                    step, _, octave = hit
                    number = instruments[n.find("instrument").get("id")]
                    natural = (
                        12 * (octave + 1) + (0, 2, 4, 5, 7, 9, 11)[STEPS.index(step)]
                    )
                    alter = number - natural if abs(number - natural) <= 2 else 0
                    letter = (
                        (step.lower() + "'" * (octave - 5))
                        if octave >= 5
                        else step + "," * (4 - octave)
                    )
                    glyph = signed_marks(alter, "^", "_") or "="
                    maps.add(
                        f"I:percmap {glyph}{letter} {letter} {number} {n.findtext('notehead', 'normal')}"
                    )
                lines[fmt].extend(sorted(maps))
                controls[fmt].extend(sorted(maps))
        key, mode, meter, division = key0, mode0, meter0, 1
        for mi, bar in enumerate(part.findall("measure"), 1):
            plan, group = [], []
            voice_numbers = [[]]
            pieces = {fmt: [] for fmt in lines}
            has_overlay = bar.find("backup") is not None
            carries = {
                fmt: {"overlay": has_overlay, "percussion": sign == "percussion"}
                for fmt in lines
            }
            cursor = Fraction()
            branch_lengths = []

            def emit_group():
                if group:
                    for fmt in lines:
                        pieces[fmt].append(
                            note_token(
                                group,
                                fmt,
                                key,
                                division,
                                carries[fmt],
                                drums,
                                instruments,
                                -sounding_octaves
                                if fmt == "123" and concert_octaves
                                else shift,
                            )
                        )
                    group.clear()

            prev_key, prev_mode, prev_meter = key, mode, meter
            for child in bar:
                if child.tag != "note" or child.find("chord") is None:
                    emit_group()
                if child.tag == "note":
                    plan.append(templates.intern(strip_note(child, division)))
                    if child.find("chord") is None:
                        cursor += Fraction(
                            int(child.findtext("duration", "0")), division
                        )
                    elif not group or child.findtext("duration", "0") != group[
                        0
                    ].findtext("duration", "0"):
                        raise ValueError("Chord has unequal lengths or no anchor")
                    group.append(child)
                    voice_numbers[-1].append(child.findtext("voice"))
                    continue
                stored = child
                if child.tag == "attributes":
                    # 普通换谱号不影响记谱音高和正文节奏。_Plain clef changes preserve written pitch and rhythm.
                    # 还原时按原事件顺序插入谱号。_Restore clefs in their exact positions among musical events.
                    if cursor and any(
                        n.tag != "measure-style"
                        and (
                            n.tag != "clef"
                            or shift
                            or n.find("clef-octave-change") is not None
                        )
                        for n in child
                    ):
                        raise ValueError(
                            "Mid-bar attributes require a separate editing profile"
                        )
                    division = int(child.findtext("divisions", str(division)))
                    key, mode, meter = settings(child, key, mode, meter)
                    transpose = child.find("transpose")
                    if concert_octaves and transpose is not None:
                        sounding_octaves = octave_transposition(transpose)
                elif child.tag == "backup":
                    if cursor != Fraction(int(child.findtext("duration")), division):
                        raise ValueError("Backup does not return to bar start")
                    stored = ET.Element("backup")
                    branch_lengths.append(str(cursor))
                    cursor = Fraction()
                    voice_numbers.append([])
                    for fmt in lines:
                        pieces[fmt].append("&")
                        carries[fmt] = {
                            "overlay": True,
                            "percussion": sign == "percussion",
                        }
                elif child.tag == "forward":
                    raise ValueError("Explicit forward is outside this trial profile")
                plan.append(~extras.intern(compact(stored)))
            emit_group()
            # 存档小节可能先出现未编号的同时发声片段。_A bar may open with an unnumbered parallel fragment.
            # 保留随后明确标出的声部编号 1 至 N。_Keep the explicit voice numbers 1 through N that follow.
            order = sorted(
                range(len(voice_numbers)),
                key=lambda j: (
                    int(next((v for v in voice_numbers[j] if v), "999"))
                    if len(voice_numbers) > 1
                    else 0
                ),
            )
            branch_lengths.append(str(cursor))
            part_info["bars"].append([bar.attrib, plan, order, branch_lengths])
            for fmt in lines:
                prefix = []
                if (key, mode) != (prev_key, prev_mode):
                    prefix.append("[K:" + key_field(key, mode, fmt) + "]")
                if meter != prev_meter:
                    prefix.append("[M:" + meter + "]")
                ending = (
                    "|]"
                    if bar.find("barline/bar-style[.='light-heavy']") is not None
                    else "|"
                )
                if (
                    bar.find("barline[@location='left']/repeat[@direction='forward']")
                    is not None
                ):
                    prefix.append("|:")
                if (
                    bar.find("barline[@location='right']/repeat[@direction='backward']")
                    is not None
                ):
                    ending = ":|"
                branches = [s.strip() for s in " ".join(pieces[fmt]).split("&")]
                music = " & ".join(branches[j] for j in order)
                lines[fmt].append(
                    " ".join(prefix + [music, ending]) + f" % @bar {pi}.{mi}"
                )
                controls[fmt].append(" ".join(prefix + [ending, f"{pi}.{mi}"]))
    supplement.update(
        templates=list(templates.index),
        extras=list(extras.index),
        controls={fmt: digest("\n".join(rows)) for fmt, rows in controls.items()},
    )
    # 两种文本共用一份记谱数据。_Both text formats share the same notation data.
    # 分别核对谱头、调号、拍号和小节位置。_Check each format’s header, keys, meters, and bar positions.
    attachment = (
        json.dumps(supplement, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    (dest / "notation.json").write_text(attachment)
    for fmt, rows in lines.items():
        rows.insert(2, "% SCORES notation-sha256 " + digest(attachment))
        (dest / ("score." + fmt)).write_text("\n".join(rows) + "\n")


NOTATION_DATA = "% SCORES notation-data-v1 "


def pack(view, supplement, output):
    if view.suffix not in {".abc", ".123"} or view.suffix != output.suffix:
        raise ValueError("Use the same ABC or 123 file type for input and output")
    text = view.read_text()
    attachment = supplement.read_text()
    if (
        NOTATION_DATA in text
        or ("% SCORES notation-sha256 " + digest(attachment)) not in text.splitlines()
    ):
        raise ValueError("Expected a matching notation supplement and unbundled text")
    data = base64.b64encode(zlib.compress(attachment.encode(), level=9)).decode("ascii")
    # 将补充数据分段写入尾部注释。_Append the supplement in chunks as trailing comments.
    # 普通阅读器仍可读取前面的正文。_Standard readers can still read the preceding score.
    lines = [NOTATION_DATA + data[i : i + 96] for i in range(0, len(data), 96)]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text.rstrip("\n") + "\n" + "\n".join(lines) + "\n")


def embedded_attachment(chunks):
    if not chunks:
        return None
    compressed = base64.b64decode("".join(chunks), validate=True)
    inflater = zlib.decompressobj()
    # 压缩体积无法反映解包后的大小。_Compressed size cannot predict the decoded size.
    # 拒绝超限、截断或拼接的数据。_Reject oversized, truncated, or concatenated data.
    raw = inflater.decompress(compressed, 64 * 1024 * 1024)
    if not inflater.eof or inflater.unused_data or inflater.unconsumed_tail:
        raise ValueError("Incomplete, oversized or trailing notation data")
    return raw.decode("utf-8")


def decode_rows(path):
    fmt = path.suffix[1:]
    rows, controls, attachment = {}, [], None
    chunks = []
    for line in path.read_text().splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(NOTATION_DATA):
            chunks.append(stripped.removeprefix(NOTATION_DATA))
            continue
        if stripped.startswith("% SCORES notation-sha256 "):
            if attachment is not None:
                raise ValueError("Duplicate notation link")
            attachment = stripped.split()[-1]
            continue
        if "% @bar " not in line:
            controls.append(stripped)
            continue
        body, address = line.rsplit("% @bar ", 1)
        words = body.split()
        fields = []
        while words and (words[0].startswith(("[K:", "[M:")) or words[0] == "|:"):
            fields.append(words.pop(0))
        end = words.pop()
        if end not in {"|", "|]", ":|"} or address in rows:
            raise ValueError(f"Invalid or repeated measure {address}")
        controls.append(" ".join(fields + [end, address]))
        rows[address] = words
    return (
        fmt,
        rows,
        digest("\n".join(controls)),
        attachment,
        embedded_attachment(chunks),
    )


def reset_length_notation(note, length):
    for child in list(note):
        if child.tag in {"beam", "dot", "time-modification"}:
            note.remove(child)
        if child.tag == "notations":
            for tup in child.findall("tuplet"):
                child.remove(tup)
    # 显示的节奏须与编辑后的时值一致。_Match the displayed rhythm to the edited duration.
    old = note.find("type")
    for name, base in TYPES.items():
        for dots in range(4):
            if Fraction(base) * (2 - Fraction(1, 2**dots)) == length:
                if old is None:
                    old = ET.Element("type")
                    before = {
                        "accidental",
                        "stem",
                        "notehead",
                        "staff",
                        "notations",
                        "lyric",
                    }
                    index = next(
                        (i for i, c in enumerate(note) if c.tag in before), len(note)
                    )
                    note.insert(index, old)
                old.text = name
                index = list(note).index(old) + 1
                for _ in range(dots):
                    note.insert(index, ET.Element("dot"))
                return
    raise ValueError(
        f"Edit to {length} quarters requires authoring the tuplet in MusicXML"
    )


def rebuild_note(template, pitch, duration, division):
    note = ET.fromstring(template)
    p = note.find("pitch")
    u = note.find("unpitched")
    if p is not None and pitch and pitch[1] is not None:
        tied_pitch = p.attrib.pop("tie-pitch-check", None)
        if tied_pitch is not None and tied_pitch != digest(str(pitch))[:16]:
            raise ValueError("Edit both endpoints of an existing tie in MusicXML")
        explicit = p.attrib.pop("explicit-alter", None)
        ET.SubElement(p, "step").text = pitch[0]
        if pitch[1] or explicit:
            ET.SubElement(p, "alter").text = str(pitch[1])
        ET.SubElement(p, "octave").text = str(pitch[2])
        acc = note.find("accidental")
        if acc is not None:
            acc.text = {
                -2: "flat-flat",
                -1: "flat",
                0: "natural",
                1: "sharp",
                2: "double-sharp",
            }[pitch[1]]
    elif u is not None and pitch and pitch[1] is None:
        if u.attrib.pop("position-check") != digest(pitch[0] + str(pitch[2]))[:16]:
            raise ValueError(
                "Change percussion staff position and instrument together in MusicXML"
            )
        ET.SubElement(u, "display-step").text = pitch[0]
        ET.SubElement(u, "display-octave").text = str(pitch[2])
    elif pitch is not None or note.find("rest") is None:
        raise ValueError("Changed note class needs a new notation supplement")
    d = note.find("duration")
    if d is not None:
        ticks = duration * division
        if ticks.denominator != 1 or ticks <= 0:
            raise ValueError(
                f"Unrepresentable duration {duration} at divisions {division}"
            )
        if d.attrib.pop("shape") != rhythm_stamp(duration):
            reset_length_notation(note, duration)
        d.text = str(ticks.numerator)
    elif duration:
        raise ValueError("Grace note gained a duration")
    return note


def decode(path, supplement_path, output):
    """核对正文和补充数据的版本与结构标记。_Check version and structure markers in the text and supplement.
    按原 MusicXML 事件顺序重建各声部。_Rebuild voices in the original MusicXML event order.
    """
    fmt, rows, signature, fingerprint, embedded = decode_rows(path)
    attachment = embedded if supplement_path is None else supplement_path.read_text()
    if attachment is None:
        raise ValueError("This file needs its notation.json companion")
    if embedded is not None and embedded != attachment:
        raise ValueError("The external and embedded notation supplements differ")
    if digest(attachment) != fingerprint:
        raise ValueError("Notation supplement does not match this score")
    s = json.loads(attachment)
    if s["version"] not in {1, 2} or s["controls"].get(fmt) != signature:
        raise ValueError(
            "Headers, bar anchors or notation edition changed; edit structural fields in MusicXML"
        )
    root = ET.fromstring(s["header"])
    template_nodes = [ET.fromstring(t) for t in s["templates"]]
    extra_nodes = [ET.fromstring(t) for t in s["extras"]]
    for pi, info in enumerate(s["parts"], 1):
        part = ET.SubElement(root, "part", info["attrs"])
        definition = root.find(f"part-list/score-part[@id='{part.get('id')}']")
        instruments = {
            i.get("id"): int(i.findtext("midi-unpitched")) - 1
            for i in definition.findall("midi-instrument")
            if i.find("midi-unpitched") is not None
        }
        inverse = {
            (step, visible): raw for step, raw, visible in info["drum_positions"]
        }
        key, mode, meter, division = 0, "major", "4/4", 1
        shift = 0
        concert_octaves = (
            fmt == "123" and s["version"] >= 2 and info.get("numbered_concert_octaves")
        )
        sounding_octaves = 0
        for mi, (attrs, plan, order, *recorded_lengths) in enumerate(info["bars"], 1):
            address = f"{pi}.{mi}"
            branches = [s.strip() for s in " ".join(rows.pop(address)).split("&")]
            if len(branches) != len(order):
                raise ValueError(f"{address}: changed voice structure")
            # 正文按声部编号排序。_Text orders voices by number.
            # MusicXML 在原事件间穿插 backup。_MusicXML interleaves backup elements with events.
            # 先还原顺序再读取音符。_Restore that order before consuming notes.
            words = iter(
                " & ".join(branches[order.index(j)] for j in range(len(order))).split()
            )
            measure = ET.SubElement(part, "measure", attrs)
            carry = {}
            cursor = Fraction()
            branch_lengths = []
            i = 0
            while i < len(plan):
                code = plan[i]
                i += 1
                if code < 0:
                    node = deepcopy(extra_nodes[~code])
                    if node.tag == "attributes":
                        division = int(node.findtext("divisions", str(division)))
                        key, mode, meter = settings(node, key, mode, meter)
                        clef = node.find("clef")
                        if clef is not None:
                            shift = int(clef.findtext("clef-octave-change", "0"))
                        transpose = node.find("transpose")
                        if concert_octaves and transpose is not None:
                            sounding_octaves = octave_transposition(transpose)
                            if sounding_octaves is None:
                                raise ValueError("实音八度与原谱的移调记号不符。")
                    if node.tag == "backup":
                        if next(words, None) != "&":
                            raise ValueError(f"{address}: voice overlay changed")
                        ticks = cursor * division
                        if ticks.denominator != 1:
                            raise ValueError("Nonintegral backup")
                        ET.SubElement(node, "duration").text = str(ticks.numerator)
                        branch_lengths.append(str(cursor))
                        cursor = Fraction()
                        carry.clear()
                    measure.append(node)
                    continue
                codes = [code]
                while (
                    i < len(plan)
                    and plan[i] >= 0
                    and template_nodes[plan[i]].find("chord") is not None
                ):
                    codes.append(plan[i])
                    i += 1
                tok = next(words, None)
                if tok is None:
                    raise ValueError(f"{address}: missing event")
                drum = template_nodes[code].find("unpitched") is not None
                pitches, ties, duration = read_token(
                    tok, fmt, key, carry, inverse, drum
                )
                if len(pitches) != len(codes):
                    raise ValueError(f"{address}: chord size changed at {tok}")
                for pitch, start, ref in zip(pitches, ties, codes):
                    template = template_nodes[ref]
                    if drum and fmt == "abc":
                        midi = instruments[template.find("instrument").get("id")]
                        natural = (
                            12 * (pitch[2] + 1)
                            + (0, 2, 4, 5, 7, 9, 11)[STEPS.index(pitch[0])]
                        )
                        expected_alter = (
                            midi - natural if abs(midi - natural) <= 2 else 0
                        )
                        if pitch[1] != expected_alter:
                            raise ValueError("Change percussion assignment in MusicXML")
                        pitch = (pitch[0], None, pitch[2])
                    elif pitch and pitch[1] is not None:
                        delta = -sounding_octaves if concert_octaves else shift
                        pitch = (pitch[0], pitch[1], pitch[2] + delta)
                    expected = template.find("tie[@type='start']") is not None
                    if fmt == "123" and drum and len(codes) > 1:
                        expected = False
                    if start != expected:
                        raise ValueError(
                            f"{address}: tie edit requires updating the note's other endpoint in MusicXML"
                        )
                    measure.append(
                        rebuild_note(s["templates"][ref], pitch, duration, division)
                    )
                cursor += duration
            if next(words, None) is not None:
                raise ValueError(f"{address}: extra event")
            branch_lengths.append(str(cursor))
            if recorded_lengths and branch_lengths != recorded_lengths[0]:
                raise ValueError(
                    f"{address}: a voice changed measure length; rebalance the durations or edit MusicXML"
                )
    if rows:
        raise ValueError("Unexpected measures")
    ET.indent(root, space="  ")
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        dir=output.parent, prefix="." + output.name + ".", delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            ET.ElementTree(root).write(stream, encoding="utf-8", xml_declaration=True)
            stream.flush()
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    enc = commands.add_parser("export")
    enc.add_argument("musicxml", type=Path)
    enc.add_argument("directory", type=Path)
    dec = commands.add_parser("import")
    dec.add_argument("text", type=Path)
    dec.add_argument("supplement", type=Path)
    dec.add_argument("musicxml", type=Path)
    bundle = commands.add_parser("pack")
    bundle.add_argument("text", type=Path)
    bundle.add_argument("supplement", type=Path)
    bundle.add_argument("output", type=Path)
    single = commands.add_parser("import-single")
    single.add_argument("text", type=Path)
    single.add_argument("musicxml", type=Path)
    args = parser.parse_args()
    if args.action == "export":
        encode(args.musicxml, args.directory)
    elif args.action == "pack":
        pack(args.text, args.supplement, args.output)
    elif args.action == "import-single":
        decode(args.text, None, args.musicxml)
    else:
        decode(args.text, args.supplement, args.musicxml)
