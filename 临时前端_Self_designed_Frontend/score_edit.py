"""按本版展示谱的符头定位母谱音符。每次保存只对母谱副本执行一条编辑指令。"""

import json
import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from copy import deepcopy
from fractions import Fraction
from typing import NamedTuple

import verovio
from display_score import concert_key, concert_pitch
from exchange import (
    KEYS,
    STEPS,
    TYPES,
    get_pitch,
    key_alter,
    key_field,
    octave_transposition,
    printable,
    reset_length_notation,
)
from masters import schema_check
from settings import INSTRUMENT_OCTAVES
from tonality import attrs_of, pitch_midi

# 编辑以四分音符为单位，落盘时乘以该位置的 divisions，避免浮点舍入改变节拍。
LENGTHS = {
    "whole": 4,
    "half": 2,
    "quarter": 1,
    "eighth": Fraction(1, 2),
    "16th": Fraction(1, 4),
}
MOVES = {"step-up": 1, "step-down": -1, "octave-up": 7, "octave-down": -7}
DEGREES = {f"degree-{degree}": degree - 1 for degree in range(1, 8)}
OPERATIONS = (
    set(MOVES) | {"sharp", "flat", "rest", "sound"} | set(LENGTHS) | set(DEGREES)
)
SPELLABLE = {
    Fraction(value) * (2 - Fraction(1, 2**dots))
    for value in TYPES.values()
    for dots in range(4)
} | {0}


class NoteContext(NamedTuple):
    """音符所在位置的记谱信息。声部和小节均用从零开始的序号定位。"""

    part_index: int
    bar_index: int
    bar: ET.Element
    divisions: int
    fifths: int | None
    mode: str
    interval: tuple[int, int, int]
    note: ET.Element


def contexts(root):
    # 属性在同一分谱中持续有效。优先读当前谱表的标记，缺失时回退到分谱默认值。
    for pi, part in enumerate(root.findall("part")):
        keys, intervals, div = {}, {}, 1
        for bi, bar in enumerate(part.findall("measure")):
            for item in bar:
                if item.tag == "attributes":
                    div = int(item.findtext("divisions", str(div)))
                    for key in item.findall("key"):
                        fifths = key.findtext("fifths")
                        keys[key.get("number")] = (
                            int(fifths) if fifths is not None else None,
                            key.findtext("mode", "major"),
                        )
                    for t in item.findall("transpose"):
                        intervals[t.get("number")] = tuple(
                            int(t.findtext(tag, "0"))
                            for tag in ("diatonic", "chromatic", "octave-change")
                        )
                elif item.tag == "note":
                    staff = item.findtext("staff", "1")
                    fifths, mode = keys.get(staff, keys.get(None, (None, "major")))
                    interval = intervals.get(staff, intervals.get(None, (0, 0, 0)))
                    yield NoteContext(pi, bi, bar, div, fifths, mode, interval, item)


def tie_chains(rows):
    """将同谱表、同声部、同音高且时间相接的延音分为一组，跨小节仍可整组编辑。"""
    chains, active = [], defaultdict(deque)
    positions = {}
    part_index, previous_bar, absolute, extent = None, None, Fraction(), Fraction()
    for i, (pi, _, bar, div, _, _, _, n) in enumerate(rows):
        if bar is not previous_bar:
            absolute = absolute + extent if pi == part_index else Fraction()
            # backup/forward 可回退或跳过时间，和弦内的音沿用首音起点。
            # 小节长度取游标到达过的最远位置，不能用最后一个声部的结束位置。
            cursor = last = extent = Fraction()
            for c in bar:
                if c.tag == "attributes":
                    div = int(c.findtext("divisions", str(div)))
                elif c.tag in {"backup", "forward", "note"}:
                    duration = Fraction(int(c.findtext("duration", "0")), div)
                    if c.tag == "note":
                        if c.find("chord") is None:
                            last, cursor = cursor, cursor + duration
                        positions[c] = absolute + last, absolute + last + duration
                    else:
                        cursor += duration if c.tag == "forward" else -duration
                    extent = max(extent, cursor)
            part_index, previous_bar = pi, bar
        types = {
            t.get("type") for t in [*n.findall("tie"), *n.findall("notations/tied")]
        }
        pitch = get_pitch(n)
        inst = n.find("instrument")
        if pitch and pitch[1] is not None:
            sound = pitch_midi(pitch)
        else:
            sound = (pitch, inst.get("id") if inst is not None else "")
        key = pi, n.findtext("voice", "1"), n.findtext("staff", "1"), sound
        on, off = positions[n]
        # 链内每个音都指向同一列表。后续追加跨小节的延音时，早先音符的映射同步生效。
        chain = (
            active[key, on].popleft()
            if "stop" in types and active.get((key, on))
            else []
        )
        chain.append(i)
        chains.append(chain)
        if "start" in types:
            active[key, off].append(chain)
    return chains


def plain_event(n):
    return (
        not (set(n.attrib) - {"id"})
        and all(
            child.tag
            in {
                "pitch",
                "rest",
                "duration",
                "type",
                "dot",
                "voice",
                "staff",
                "stem",
                "accidental",
                "beam",
            }
            for child in n
        )
        and n.find("rest[@measure='yes']") is None
    )


def following(bar, n):
    index = list(bar).index(n) + 1
    return bar[index] if index < len(bar) else None


def pitch_text(p):
    if p is None:
        return "休止符"
    if p[1] is None:
        return "打击乐"
    return p[0] + ("♯" * p[1] if p[1] > 0 else "♭" * -p[1]) + str(p[2])


def instrument_octave(part):
    """只有整条分谱采用同一八度时才开放修正，0 表示同高，None 表示不可整轨修改。"""
    if (
        part.find(".//pitch") is None
        or part.find(".//unpitched") is not None
        or part.find(".//clef-octave-change") is not None
        or part.find(".//instrument-change") is not None
    ):
        return None
    intervals = part.findall("measure/attributes/transpose")
    if not intervals:
        return 0
    first = part.find("measure")
    first_attributes = next(
        (
            node
            for node in first
            if node.tag in {"attributes", "note", "forward", "backup"}
        ),
        None,
    )
    if first_attributes is None or intervals[0] not in first_attributes.findall(
        "transpose"
    ):
        return None
    octaves = {octave_transposition(t) for t in intervals}
    return octaves.pop() if len(octaves) == 1 else None


def set_instrument_octave(part, octave):
    # 只改 transpose。保留五线谱的书面音高，让播放和首调简谱按实音重新计算。
    if instrument_octave(part) is None:
        raise ValueError(
            "这条分谱含有独立谱表、八度谱号或中途移调，请分段核对乐器记法。"
        )
    for attrs in part.findall("measure/attributes"):
        for node in attrs.findall("transpose"):
            attrs.remove(node)
    if octave:
        attrs = attrs_of(part.find("measure"))
        node = ET.Element("transpose")
        for tag, value in (
            ("diatonic", 0),
            ("chromatic", 0),
            ("octave-change", octave),
        ):
            ET.SubElement(node, tag).text = str(value)
        tail_tags = {"for-part", "directive", "measure-style"}
        position = next(
            (i for i, child in enumerate(attrs) if child.tag in tail_tags), len(attrs)
        )
        attrs.insert(position, node)


def allowed_actions(row, refs, master_rows, chains):
    """按母谱计算可选命令，展示谱补出的符号可能没有对应音符。"""
    if not refs:
        return []
    original = master_rows[refs[0]]
    first = original.note
    after = following(original.bar, first)
    pitch = get_pitch(row.note)
    actions = []
    if pitch and pitch[1] is not None:
        actions.extend(["sharp", "flat", "octave-up", "octave-down"])
        if original.fifths is not None:
            actions.extend(["step-up", "step-down"])
            actions.extend(DEGREES)

    # 合并符头、延音链、和弦和带播放偏移的事件不能由单个符头安全调整时值。
    single = (
        len(refs) == 1
        and len(chains[refs[0]]) == 1
        and plain_event(first)
        and (after is None or after.find("chord") is None)
        and first.findtext("duration") == row.note.findtext("duration")
        and not any(row.note.get(attr) for attr in ("attack", "release"))
    )
    if not single:
        return actions
    if pitch is not None or original.fifths is not None:
        actions.append("rest" if pitch else "sound")

    div = original.divisions
    old = Fraction(int(first.findtext("duration")), div)
    extra = Fraction()
    if compatible_rest(first, after):
        extra = Fraction(int(after.findtext("duration")), div)
    for label, length in LENGTHS.items():
        # 剩余拍数必须能记作一个休止符或正好用完，且新时值能编码为整数。
        if (
            length != old
            and old + extra - length in SPELLABLE
            and (Fraction(length) * div).denominator == 1
        ):
            actions.append(label)
    return actions


def editor_note(row, carries, actions):
    """五线谱显示记谱音名，首调简谱按该处的实音调号计算级数。"""
    n = row.note
    pitch = get_pitch(n)
    number, key = None, None
    if row.fifths is not None and -7 <= row.fifths <= 7:
        concert = concert_key(row.fifths, row.interval)
        sounding = (
            concert_pitch(pitch, *row.interval)
            if pitch and pitch[1] is not None
            else pitch
        )
        # 临时升降号只在同一小节、谱表和声部内延续，转调后重新开始记录。
        lane = (
            row.part_index,
            row.bar_index,
            n.findtext("staff", "1"),
            n.findtext("voice", "1"),
        )
        if lane not in carries or carries[lane][0] != concert:
            carries[lane] = concert, {}
        number = printable(sounding, "123", concert, carries[lane][1], {})
        key = key_field(concert, row.mode, "123")
    return {
        "p": row.part_index,
        "b": row.bar_index,
        "voice": n.findtext("voice", "1"),
        "written": pitch_text(pitch),
        "degree": number,
        "key": key,
        "beats": str(Fraction(int(n.findtext("duration", "0")), row.divisions)),
        "type": n.findtext("type"),
        "dots": len(n.findall("dot")),
        "tuplet": n.findtext("time-modification/actual-notes"),
        "tie": n.find("tie[@type='start']") is not None,
        "chord": n.find("chord") is not None,
        "actions": actions,
    }


def build_editor(master, staff, sources, output, *, optical_staff=False):
    original_score = ET.parse(master).getroot()
    master_rows = list(contexts(original_score))
    chains = tie_chains(master_rows)
    root = ET.parse(staff).getroot()
    parts = []
    for part in root.findall("part"):
        part_id = part.get("id")
        definition = root.find(f"part-list/score-part[@id='{part_id}']")
        entry = {
            "name": definition.findtext("part-name") or part_id,
            "bars": [bar.get("number") for bar in part.findall("measure")],
        }
        if optical_staff:
            original = original_score.find(f"part[@id='{part_id}']")
            entry["instrumentOctave"] = (
                instrument_octave(original) if original is not None else None
            )
        parts.append(entry)

    # derive 提供与展示音符同序的母谱索引。两者长度不一致时拒绝发布错误的编辑映射。
    notes, lookup, carries = [], {}, {}
    for i, (row, refs) in enumerate(zip(contexts(root), sources, strict=True)):
        node_id = f"scnote-{i}"
        row.note.set("id", node_id)  # 只写入交给 Verovio 的内存副本。
        actions = allowed_actions(row, refs, master_rows, chains)
        notes.append(editor_note(row, carries, actions))
        lookup[node_id] = sorted({k for j in refs for k in chains[j]})

    toolkit = verovio.toolkit()
    toolkit.setOptions(
        {
            "pageWidth": 1850,
            "pageHeight": max(2300, len(parts) * 230),
            "scale": 44,
            "condense": "auto",
            "condenseFirstPage": True,
            "header": "none",
            "footer": "none",
            "breaks": "auto",
            "svgViewBox": True,
            "xmlIdSeed": 1,
        }
    )
    if not toolkit.loadData(ET.tostring(root, encoding="unicode")):
        raise ValueError("谱面编辑排版失败")
    pages = toolkit.getPageCount()
    if not 1 <= pages <= 320:
        raise ValueError("编辑页数超出范围")
    for page in range(1, pages + 1):
        svg = toolkit.renderToSVG(page)
        for group in ET.fromstring(svg).iter():
            note_id = group.get("id", "")
            if note_id in lookup:
                notes[int(note_id[7:])]["page"] = page
        (output / f"page-{page}.svg").write_text(svg)
    # 前端只拿到展示索引。真正的母谱定位表留在运行目录，由服务端按符头 ID 查找。
    index = {"parts": parts, "notes": notes, "pages": pages}
    (output / "index.json").write_text(json.dumps(index, ensure_ascii=False))
    (output.parent.parent / "运行/editor-map.json").write_text(json.dumps(lookup))
    return pages


def compatible_rest(n, other):
    return (
        other is not None
        and other.tag == "note"
        and other.find("rest") is not None
        and plain_event(other)
        and all(
            n.findtext(k, "1") == other.findtext(k, "1") for k in ("voice", "staff")
        )
    )


def set_pitch(n, pitch):
    original = n.find("pitch")
    if original is None:
        original = n.find("rest")
    index = list(n).index(original)
    n.remove(original)
    p = ET.Element("pitch")
    step, alter, octave = pitch
    if not 0 <= octave <= 9 or abs(alter) > 2:
        raise ValueError("这次修改超出可编辑的音域或升降记号范围。")
    ET.SubElement(p, "step").text = step
    if alter:
        ET.SubElement(p, "alter").text = str(alter)
    ET.SubElement(p, "octave").text = str(octave)
    n.insert(index, p)
    acc = n.find("accidental")
    if acc is not None:
        n.remove(acc)


def duration(n, value, div):
    n.find("duration").text = str(int(value * div))
    reset_length_notation(n, Fraction(value))


def edit_length(bar, n, div, value):
    """只在当前音和紧随的同声部休止之间分配时值，后续起音位置保持不变。"""
    old = Fraction(int(n.findtext("duration")), div)
    rest = following(bar, n)
    existing = compatible_rest(n, rest)
    space = Fraction(int(rest.findtext("duration")), div) if existing else 0
    remainder = old + space - value
    if remainder < 0 or (Fraction(value) * div).denominator != 1:
        raise ValueError("后方休止不足，无法在保持本小节总时值时延长。")
    duration(n, value, div)
    if not remainder:
        if existing:
            bar.remove(rest)
        return
    if not existing:
        rest = ET.Element("note")
        ET.SubElement(rest, "rest")
        ET.SubElement(rest, "duration")
        for field in ("voice", "type", "staff"):
            if n.find(field) is not None:
                rest.append(deepcopy(n.find(field)))
        bar.insert(list(bar).index(n) + 1, rest)
    duration(rest, remainder, div)


def apply_edit(master, dest, edit):
    op = edit["operation"]
    if (op not in OPERATIONS and op not in INSTRUMENT_OCTAVES) or op not in edit[
        "allowed"
    ]:
        raise ValueError("这个音符的当前记法不支持此项修改。")
    tree = ET.parse(master)
    rows = list(contexts(tree.getroot()))
    refs = edit["refs"]
    base = rows[refs[0]]
    if op in INSTRUMENT_OCTAVES:
        if any(rows[i].part_index != base.part_index for i in refs):
            raise ValueError("请选择同一条乐器分谱。")
        set_instrument_octave(
            tree.findall("part")[base.part_index], INSTRUMENT_OCTAVES[op]
        )
        tree.write(dest, encoding="utf-8", xml_declaration=True)
        schema_check(dest)
        return base.part_index + 1, INSTRUMENT_OCTAVES[op]
    # 延音链可能跨越调号变更。所有片段统一以链首音高和调号计算，避免逐段重复移调。
    base_pitch = get_pitch(base.note)
    for ref in refs:
        _, _, bar, div, key, _, _, n = rows[ref]
        p = base_pitch
        if op in LENGTHS:
            edit_length(bar, n, div, Fraction(LENGTHS[op]))
        elif op == "sound":
            tonic = KEYS[key + 7][0]
            set_pitch(n, (tonic, key_alter(tonic, key), 4))
        elif op == "rest":
            pitch = n.find("pitch")
            pos = list(n).index(pitch)
            n.remove(pitch)
            n.insert(pos, ET.Element("rest"))
            for tag in ("accidental", "stem"):
                child = n.find(tag)
                if child is not None:
                    n.remove(child)
        elif op in {"sharp", "flat"}:
            set_pitch(n, (p[0], p[1] + (1 if op == "sharp" else -1), p[2]))
        else:
            old = STEPS.index(p[0])
            movement = (
                (DEGREES[op] - (old - 4 * base.fifths) % 7)
                if op in DEGREES
                else MOVES[op]
            )
            octave, step = divmod(p[2] * 7 + old + movement, 7)
            target = STEPS[step]
            if op in DEGREES:
                alter = key_alter(target, base.fifths)
            else:
                alter = p[1]
                if target != p[0]:
                    alter = (
                        p[1]
                        - key_alter(p[0], base.fifths)
                        + key_alter(target, base.fifths)
                    )
            set_pitch(n, (target, alter, octave))
    tree.write(dest, encoding="utf-8", xml_declaration=True)
    schema_check(dest)
