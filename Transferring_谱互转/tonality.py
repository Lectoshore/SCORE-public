"""排版前确定实音调性。_Determine the concert key before engraving.
按四分音符记录转调位置。_Track key changes in quarter-note units.
换算各乐器的记谱调号。_Derive the written key signature for each instrument.
"""

import json
import shutil
import xml.etree.ElementTree as ET
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from math import sqrt
from pathlib import Path

from exchange import (
    KEYS,
    MINOR_KEYS,
    STEPS,
    TYPES,
    get_pitch,
    key_alter,
    reset_length_notation,
)
from jianpu_xml import identification
from masters import notation_ties, schema_check

FIELD = "SCORES.key-source.v1"
GENERATED = ".//miscellaneous-field[@name='SCORES.source-abc-header']"
NAT = (0, 2, 4, 5, 7, 9, 11)
# 用 Krumhansl–Kessler 大小调分布匹配 12 个主音。_Test all 12 tonics against Krumhansl–Kessler major and minor profiles.
PROFILES = (
    (6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88),
    (6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17),
)


def load_tonality_catalog():
    """用本地索引补回旧实验谱的 MIDI 调号和拍号。_Restore MIDI keys and meters in older trials from a local index.
    独立部署可省略索引。_Standalone deployments may omit the index.
    """
    path = Path(__file__).parent / "tools/gold-tonality.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        # 索引损坏或无权读取时须报错。_Report a corrupt or inaccessible index.
        # 避免历史谱被悄悄换调。_This prevents silent key changes in older scores.
        return {}


def signature(root):
    digest = sha256()
    for part in root.findall("part"):
        digest.update(b"P")
        for bar in part.findall("measure"):
            digest.update(b"|")
            for n in bar.findall("note"):
                value = (
                    get_pitch(n),
                    n.findtext("duration"),
                    n.find("chord") is not None,
                    tuple(t.get("type") for t in n.findall("tie")),
                )
                digest.update(repr(value).encode())
    return digest.hexdigest()


def from_name(name):
    names = MINOR_KEYS if name.endswith("m") else KEYS
    return names.index(name) - 7, "minor" if names is MINOR_KEYS else "major"


def name_of(fifths, mode):
    return (MINOR_KEYS if mode == "minor" else KEYS)[fifths + 7]


def key_node(fifths, mode):
    k = ET.Element("key")
    ET.SubElement(k, "fifths").text = str(fifths)
    ET.SubElement(k, "mode").text = mode
    return k


def attrs_of(bar):
    for element in bar:
        if element.tag == "attributes":
            return element
        if element.tag in {"note", "backup", "forward"}:
            break
    attrs = ET.Element("attributes")
    bar.insert(0, attrs)
    return attrs


def set_key(attrs, fifths, mode):
    for k in attrs.findall("key"):
        attrs.remove(k)
    pos = next(
        (
            i
            for i, c in enumerate(attrs)
            if c.tag not in {"divisions", "footnote", "level"}
        ),
        len(attrs),
    )
    attrs.insert(pos, key_node(fifths, mode))


def pitch_midi(p):
    return 12 * (p[2] + 1) + NAT[STEPS.index(p[0])] + p[1]


def estimate(root, *, before=None):
    """按实音持续时长估计主调。_Estimate the main key from sounding pitch durations.
    可用 before 截取首次转调前的片段来补齐起始调。_Set before to the first modulation to infer a missing opening key.
    """
    bins = [0.0] * 12
    for part in root.findall("part"):
        local = [0.0] * 12
        div, shift = 1, 0
        origin = F()
        for bar in part.findall("measure"):
            if before is not None and origin >= before:
                break
            cursor = onset = extent = F()
            for item in bar:
                if item.tag == "attributes":
                    div = int(item.findtext("divisions", str(div)))
                    t = item.find("transpose")
                    if t is not None:
                        shift = int(t.findtext("chromatic", "0"))
                elif item.tag in {"backup", "forward", "note"}:
                    duration = F(int(item.findtext("duration", "0")), div)
                    if item.tag == "note":
                        # 和弦共用起点，游标只推进一次。_A chord starts together and advances the cursor once.
                        # 各音分别计入对应音级。_Count each note toward its pitch class.
                        if item.find("chord") is None:
                            onset, cursor = cursor, cursor + duration
                        if item.find("pitch") is not None:
                            used = duration
                            if before is not None:
                                used = max(0, min(duration, before - origin - onset))
                            local[(pitch_midi(get_pitch(item)) + shift) % 12] += float(
                                used
                            )
                    else:
                        cursor += duration if item.tag == "forward" else -duration
                    extent = max(extent, cursor)
            origin += extent
        # 各分谱按总时长的平方根归一化。_Normalize each part by the square root of its total duration.
        # 避免密集伴奏压过其他声部。_This keeps dense accompaniment from dominating other parts.
        scale = sqrt(sum(local)) or 1
        bins = [x + y / scale for x, y in zip(bins, local)]
    if sum(v > 0 for v in bins) < 3:
        raise ValueError("可用于判调的音级不足，请指定调性后再导出首调简谱。")
    mean = sum(bins) / 12
    centered = [x - mean for x in bins]
    norm = sqrt(sum(x * x for x in centered))
    if norm < 1e-9:
        raise ValueError("音级分布无法区分调性，请指定调性。")
    ranked = []
    c_fit = None
    for minor, profile in enumerate(PROFILES):
        avg = sum(profile) / 12
        scale = sqrt(sum((x - avg) ** 2 for x in profile))
        for tonic in range(12):
            corr = sum(
                centered[i] * (profile[(i - tonic) % 12] - avg) for i in range(12)
            ) / (scale * norm)
            circle = [
                f for f in range(-7, 8) if (7 * f + (9 if minor else 0)) % 12 == tonic
            ]
            f = min(circle, key=lambda val: (abs(val), val))
            scale_degrees = (0, 2, 3, 5, 7, 8, 10) if minor else (0, 2, 4, 5, 7, 9, 11)
            outside = sum(
                bins[i] for i in range(12) if (i - tonic) % 12 not in scale_degrees
            ) / sum(bins)
            fit = corr - outside
            if tonic == 0 and not minor:
                c_fit = fit
            ranked.append((fit, name_of(f, "minor" if minor else "major"), corr))
    ranked.sort(reverse=True)
    return ranked[0][1], {
        "correlation": round(ranked[0][2], 3),
        "alternative": ranked[1][1],
        "margin": round(ranked[0][0] - ranked[1][0], 3),
        "gain_over_c": round(ranked[0][0] - c_fit, 3),
    }


def spelling(p, fifths):
    absolute = pitch_midi(p)
    pc = absolute % 12
    options = []
    for i, step in enumerate(STEPS):
        alter = (pc - NAT[i] + 6) % 12 - 6
        if abs(alter) > 1:
            continue
        octv = (absolute - alter - NAT[i]) // 12 - 1
        score = (
            abs(alter - key_alter(step, fifths)),
            abs(alter),
            int(p[0] != step),
            int(alter > 0 if fifths < 0 else alter < 0),
        )
        options.append((score, (step, alter, octv)))
    return min(options)[1]


def respell(note, fifths):
    p = get_pitch(note)
    if not p or p[1] is None:
        return
    step, alter, octave = spelling(p, fifths)
    elem = note.find("pitch")
    elem.find("step").text = step
    elem.find("octave").text = str(octave)
    a = elem.find("alter")
    if alter:
        if a is None:
            a = ET.Element("alter")
            elem.insert(1, a)
        a.text = str(alter)
    elif a is not None:
        elem.remove(a)
    a = note.find("accidental")
    if a is not None:
        note.remove(a)


def measure_length(bar, div):
    """用游标最远位置计小节长度。_Measure each bar by the furthest cursor position.
    多声部的 backup 会回退游标，直接累加会重复。_A backup rewinds the cursor, so summing voices would count time twice.
    """
    cursor = extent = 0
    for n in bar:
        if n.tag == "backup":
            cursor -= int(n.findtext("duration"))
        elif n.tag == "forward" or (n.tag == "note" and n.find("chord") is None):
            cursor += int(n.findtext("duration", "0"))
        extent = max(cursor, extent)
    return F(extent, div)


def rebar(part, meters):
    """按 MIDI 拍号重建量化后单声部的小节线。_Rebar the quantized single voice using MIDI time signatures.
    跨线和弦的各音同时拆分。_Split all notes of a chord together at the barline.
    """
    old = part.findall("measure")
    div = int(old[0].findtext("attributes/divisions"))
    if any(b.find("backup") is not None or b.find("forward") is not None for b in old):
        raise ValueError("此源谱的多声部拍号恢复需要人工确认。")
    end = sum(measure_length(b, div) for b in old)
    starts, t, m = [], F(0), 0
    while t < end:
        if m + 1 < len(meters) and t == meters[m + 1][0]:
            m += 1
        num, den = meters[m][1:]
        stop = min(
            end, t + F(4 * num, den), meters[m + 1][0] if m + 1 < len(meters) else end
        )
        if stop <= t:
            raise ValueError("源拍号事件顺序有误")
        starts.append((t, stop, num, den))
        t = stop
    legal = sorted(
        {
            F(v) * (2 - F(1, 2**d))
            for v in TYPES.values()
            for d in range(3)
            if (F(v) * (2 - F(1, 2**d)) * div).denominator == 1
        },
        reverse=True,
    )
    new = []
    for i, (start, stop, num, den) in enumerate(starts):
        bar = ET.Element("measure", number=str(i + 1))
        if stop - start != F(4 * num, den):
            bar.set("implicit", "yes")
        if not i:
            bar.extend(deepcopy(c) for c in old[0] if c.tag != "note")
        if not i or (num, den) != starts[i - 1][2:]:
            attrs = attrs_of(bar)
            time = attrs.find("time")
            if time is None:
                time = ET.Element("time")
                idx = next(
                    (
                        j
                        for j, c in enumerate(attrs)
                        if c.tag not in {"divisions", "key"}
                    ),
                    len(attrs),
                )
                attrs.insert(idx, time)
            time.clear()
            ET.SubElement(time, "beats").text = str(num)
            ET.SubElement(time, "beat-type").text = str(den)
        new.append(bar)
    pos, bi = F(), 0
    for bar in old:
        groups = []
        for n in bar.findall("note"):
            if n.find("chord") is None:
                groups.append([])
            groups[-1].append(n)
        for group in groups:
            duration = F(int(group[0].findtext("duration")), div)
            begin, limit = pos, pos + duration
            while pos < limit:
                if pos == starts[bi][1]:
                    bi += 1
                available = min(starts[bi][1], limit) - pos
                # 先写本小节能容纳的最长时值。_Write the longest note value that fits this bar.
                # 用延音线保留剩余时值。_Tie notes to preserve the remaining duration.
                length = next(v for v in legal if v <= available)
                for src in group:
                    n = deepcopy(src)
                    if length != duration:
                        n.find("duration").text = str(int(length * div))
                        reset_length_notation(n, length)
                        if n.find("rest") is None:
                            notation_ties(
                                n,
                                pos + length < limit
                                or src.find("tie[@type='start']") is not None,
                                pos > begin
                                or src.find("tie[@type='stop']") is not None,
                            )
                        elif n.find("rest") is not None:
                            n.find("rest").attrib.pop("measure", None)
                    new[bi].append(n)
                pos += length
    part[:] = new


def authored_schedule(root):
    part = next(
        (p for p in root.findall("part") if p.find(".//pitch") is not None),
        root.find("part"),
    )
    if part is None:
        return []
    result = []
    offset, div, shift = F(), 1, 0
    for bar in part.findall("measure"):
        beat = F()
        extent = F()
        for c in bar:
            if c.tag == "attributes":
                div = int(c.findtext("divisions", str(div)))
                t = c.find("transpose")
                if t is not None:
                    shift = int(t.findtext("chromatic", "0"))
                k = c.find("key")
                if k is not None and k.find("fifths") is not None:
                    f = int(k.findtext("fifths"))
                    mode = k.findtext("mode", "major")
                    if not -7 <= f <= 7 or mode not in {"minor", "major"}:
                        return []
                    if shift % 12:
                        f = min(
                            (
                                i
                                for i in range(-7, 8)
                                if (7 * (i - f) - shift) % 12 == 0
                            ),
                            key=abs,
                        )
                    name = name_of(f, mode)
                    if not result or result[-1][1] != name:
                        result.append([str(offset + beat), name])
            elif c.tag in {"backup", "forward"} or (
                c.tag == "note" and c.find("chord") is None
            ):
                beat += F(int(c.findtext("duration", "0")), div) * (
                    -1 if c.tag == "backup" else 1
                )
                extent = max(extent, beat)
        offset += extent
    return result


def resolve(source, destination, choice="auto", known=None, *, midi_reference=None):
    """自动模式保留可信的调号变化。_Auto mode keeps reliable key changes.
    detect 重估全曲。_The detect option reassesses the entire score.
    指定调名时重写调号与等音拼写。_An explicit key updates signatures and enharmonic spellings.
    """
    tree = ET.parse(source)
    root = tree.getroot()
    recorded = root.find(f".//miscellaneous-field[@name='{FIELD}']")
    generated = root.find(GENERATED) is not None
    # MIDI 自带指挥轨。_MIDI supplies its own conductor track.
    # 仅旧 ABC 母谱和指定来源的历史任务需查索引。_Look up only legacy ABC masters and older jobs with an explicit source.
    needs_catalog = known or (generated and recorded is None)
    catalog = (
        load_tonality_catalog() if midi_reference is None and needs_catalog else {}
    )
    original = known or (signature(root) if catalog else "")
    reference = (
        midi_reference if midi_reference is not None else catalog.get(original, {})
    )
    initial = root.find("part/measure/attributes/key/fifths")
    if choice == "auto" and recorded is not None:
        try:
            result = json.loads(recorded.text)
        except (ValueError, TypeError):
            result = {}
        # 编辑或重新导入后核对实际调号。_Check signatures after editing or reimporting.
        # 仅在与来源记录一致时复用判调结果。_Reuse the key estimate only if the source record still matches.
        methods = {
            "原始 MIDI 调号",
            "手动指定",
            "音符推断",
            "音符推断（原 MIDI 标 C）",
            "调性待确认",
            "无固定音高",
            "原始 MIDI 调号（开头推断）",
            "原始 MIDI 调号（开头暂用参照调）",
        }
        if (
            isinstance(result, dict)
            and isinstance(result.get("method"), str)
            and result["method"] in methods
            and result.get("keys") == authored_schedule(root)
            and isinstance(result.get("confidence", {}), dict)
        ):
            shutil.copyfile(source, destination)
            return {
                k: v
                for k, v in result.items()
                if k in {"method", "keys", "confidence", "source_id", "declared"}
            }
    if choice == "auto" and not reference and initial is not None:
        if recorded is not None:
            root.find("identification/miscellaneous").remove(recorded)
            tree.write(destination, encoding="utf-8", xml_declaration=True)
        else:
            shutil.copyfile(source, destination)
        return {"method": "原谱标注", "keys": authored_schedule(root)}
    confidence = None
    declared = None
    if choice == "auto" and reference.get("keys"):
        schedule = [(F(pos), name) for pos, name in reference["keys"]]
        method = "原始 MIDI 调号"
        if schedule[0][0] > 0:
            try:
                first_name, confidence = estimate(root, before=schedule[0][0])
                method = "原始 MIDI 调号（开头推断）"
            except ValueError:
                first_name = "C"
                method = "原始 MIDI 调号（开头暂用参照调）"
            schedule.insert(0, (F(), first_name))
        # 部分导出器默认写 C 调。_Some exporters default to C major.
        # 只复核全曲唯一的 C 调，保留明确转调。_Recheck only a lone C major key and preserve explicit modulations.
        if reference["keys"] == [["0", "C"]]:
            try:
                candidate, evidence = estimate(root)
            except ValueError:
                candidate, evidence = "C", {}
            if candidate != "C":
                confidence = {**evidence, "candidate": candidate}
                if evidence["gain_over_c"] > 0.55:
                    declared = "C"
                    schedule = [(F(), candidate)]
                    method = "音符推断（原 MIDI 标 C）"
    elif choice in {"auto", "detect"}:
        try:
            name, confidence = estimate(root)
            method = "音符推断"
        except ValueError:
            if midi_reference is None:
                raise
            name = "C"
            method = "调性待确认" if root.find(".//pitch") is not None else "无固定音高"
        schedule = [(F(), name)]
    else:
        from_name(choice)
        schedule = [(F(), choice)]
        method = "手动指定"
    if (
        midi_reference is not None
        and choice == "auto"
        and root.find(".//pitch") is None
    ):
        # 纯鼓轨也可能带合奏调号。_A drums-only track may carry the ensemble’s key.
        # 母谱保留调号，结果标明无固定音高。_Keep the key in the master and flag the result as unpitched.
        method = "无固定音高"
        confidence = None
    meters = [(F(pos), n, d) for pos, n, d in reference.get("meters", [])]
    # 仅修复一次拍号，保留编辑后的小节线。_Repair meter only once to preserve edited barlines.
    if recorded is None and len(meters) > 1:
        for part in root.findall("part"):
            rebar(part, meters)
    result = {
        "method": method,
        "keys": [
            [str(pos), name]
            for i, (pos, name) in enumerate(schedule)
            if i == 0 or name != schedule[i - 1][1]
        ],
    }
    if original in catalog:
        result["source_id"] = original
    if confidence is not None:
        result["confidence"] = confidence
    if declared is not None:
        result["declared"] = declared
    for part in root.findall("part"):
        pos, div, k, shift = F(), 1, 0, 0
        last_written = None
        for bar in part.findall("measure"):
            while k + 1 < len(schedule) and schedule[k + 1][0] <= pos:
                k += 1
            attrs = bar.find("attributes")
            div = int(bar.findtext("attributes/divisions", str(div)))
            tr = bar.find("attributes/transpose")
            if tr is not None:
                shift = int(tr.findtext("chromatic", "0"))
            f, mode = from_name(schedule[k][1])
            if shift % 12:
                # 五度圈每步为七个半音。_Each step on the circle of fifths spans seven semitones.
                # 由实音调逆推记谱调，保持移调乐器的实音。_Derive the written key from the concert key to preserve playback pitch.
                circle = [i for i in range(-7, 8) if (7 * (i - f) + shift) % 12 == 0]
                f = min(circle, key=lambda i: (abs(i), i))
            if last_written != (f, mode) or (
                attrs is not None and attrs.find("key") is not None
            ):
                set_key(attrs_of(bar), f, mode)
            last_written = f, mode
            if generated or choice != "auto" or initial is None:
                for n in bar.findall("note"):
                    respell(n, f)
            pos += measure_length(bar, div)
    ident = identification(root)
    misc = ident.find("miscellaneous")
    if misc is None:
        misc = ET.SubElement(ident, "miscellaneous")
    field = (
        recorded
        if recorded is not None
        else ET.SubElement(misc, "miscellaneous-field", name=FIELD)
    )
    field.text = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
    tree.write(destination, encoding="utf-8", xml_declaration=True)
    schema_check(destination)
    return result
