"""用 Audiveris 谱表坐标复核原谱中漏识的符头和附点。_Use Audiveris staff geometry to check for missed heads and dots."""

from collections import defaultdict
from copy import deepcopy
from fractions import Fraction as F
from statistics import median
import re
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from PIL import Image
from exchange import STEPS, key_alter, reset_length_notation
from staff_alignment import Event
from staff_glyphs import complete_symbols
from staff_raster import (
    visual_symbols,
    RasterLines,
    graph_heads,
    combine_heads,
    tuplet_samples,
)
from staff_shapes import PageLines, physical_lane

HEADS = {0xE0A2: "whole", 0xE0A3: "half", 0xE0A4: "black"}
ACC = {0xE260: -1, 0xE261: 0, 0xE262: 1, 0xE263: 2, 0xE264: -2}


def line_y(line, x):
    points = line.findall("point")
    if not points:
        return 0
    a = points[0]
    for b in points[1:]:
        if float(b.get("x")) >= x:
            scale = (x - float(a.get("x"))) / max(
                1, float(b.get("x")) - float(a.get("x"))
            )
            return float(a.get("y")) + scale * (float(b.get("y")) - float(a.get("y")))
        a = b
    return float(a.get("y"))


def diatonic(p):
    return int(p.findtext("octave")) * 7 + STEPS.index(p.findtext("step"))


def pitch_at(row, x, y):
    base = row.get("startingBase", row["base"])
    for at, value in row.get("positionClefs", ()):
        if at > x:
            break
        base = value
    return base + round(2 * (line_y(row["lines"][4], x) - y) / row["spacing"])


def note_shape(note):
    return {"whole": "whole", "half": "half"}.get(note.findtext("type"), "black")


def bar_states(root):
    states = {}
    for pi, p in enumerate(root.findall("part")):
        clefs, keys = {}, {}
        for mi, bar in enumerate(p.findall("measure")):
            for c in bar.findall("attributes/clef"):
                sign = c.findtext("sign")
                line = c.findtext("line")
                if sign in {"G", "F", "C"} and line:
                    ref = {"G": 4 * 7 + 4, "F": 3 * 7 + 3, "C": 4 * 7}[sign]
                    clefs[int(c.get("number", "1"))] = (
                        ref
                        - 2 * (int(line) - 1)
                        + 7 * int(c.findtext("clef-octave-change", "0"))
                    )
            for k in bar.findall("attributes/key"):
                if k.findtext("fifths") is not None:
                    keys[int(k.get("number", "0"))] = int(k.findtext("fifths"))
            states[pi, mi] = (dict(clefs), dict(keys))
    return states


class StaffEvidence:
    def __init__(self, source, pages, bookfile, root, work):
        self.rows = {}
        self.fixes = []
        self.last_vector = None
        self.octaves = []
        self.work = work
        self.states = bar_states(root)
        index = 0
        logpath = work / "engine.log"
        if not logpath.exists():
            logpath = bookfile.parent.parent / "engine.log"
        logs = logpath.read_text(errors="replace") if logpath.exists() else ""
        hints = [
            (int(x), int(y))
            for x, y in re.findall(
                r"No chord linked to OctaveShiftInter[^\n]+?x=(\d+),y=(\d+)", logs
            )
        ]
        numerals = None
        chord_patterns = []
        with ZipFile(bookfile) as z:
            for num, page in enumerate(pages, 1):
                name = f"sheet#{num}/sheet#{num}.xml"
                if name not in z.namelist() or z.getinfo(name).file_size > 64 * 1024**2:
                    return
                sheet = ET.fromstring(z.read(name))
                with Image.open(page) as canvas:
                    size = canvas.size
                widths = {}
                symbols = (
                    complete_symbols(source, num, size, work, widths)
                    if source.suffix.lower() == ".pdf"
                    else []
                )
                systems = sheet.findall("page/system")
                spacing = float(sheet.find("scale/interline").get("main"))
                vector = any(code in HEADS for code, x, y in symbols)
                paths = (
                    PageLines(work / f"staff-symbols-{num}.svg", size)
                    if vector
                    else RasterLines(page, spacing)
                )
                if vector and num == len(pages):
                    self.last_vector = (symbols, paths, widths, page, num)
                if not vector:
                    widths = paths.widths
                    if numerals is None:
                        numerals = tuplet_samples(pages, z)
                for system in systems:
                    native = [] if vector else graph_heads(system, paths, spacing)
                    system_symbols = (
                        symbols
                        if vector
                        else [
                            (code, x, y)
                            for code, x, y, confidence in visual_symbols(
                                page, system, spacing, hints, native, numerals
                            )
                            if confidence >= (0.78 if code in HEADS else 0.76)
                        ]
                    )
                    if not vector:
                        system_symbols = combine_heads(system_symbols, native, spacing)
                        if len(pages) > 1:
                            from staff_scan_heads import chord_heads, slashed_graces

                            system_symbols += chord_heads(
                                system, paths, system_symbols, spacing, chord_patterns
                            )
                            system_symbols += slashed_graces(
                                system, paths, system_symbols, spacing
                            )
                    flags = [
                        (c, x, y) for c, x, y in system_symbols if 0xE240 <= c <= 0xE24B
                    ]
                    # 换行处预告的拍号或调号沿用上小节编号。_Courtesy key or meter changes use the prior bar number.
                    stacks = [
                        stack
                        for stack in system.findall("stack")
                        if stack.get("special") != "CAUTIONARY"
                    ]
                    staffs = [
                        (
                            int(part.get("id")) - 1,
                            si + 1,
                            st.findall("lines/line"),
                            st.find("header"),
                        )
                        for part in system.findall("part")
                        for si, st in enumerate(part.findall("staff"))
                        if len(st.findall("lines/line")) == 5
                    ]
                    owners = {}
                    for staff, geometry in zip(
                        (
                            st
                            for st in system.findall("part/staff")
                            if len(st.findall("lines/line")) == 5
                        ),
                        staffs,
                    ):
                        owners[staff.get("id")] = geometry
                    head_staff = defaultdict(list)
                    for head in system.findall("sig/inters/head"):
                        box = head.find("bounds")
                        if (
                            box is not None
                            and head.get("staff") in owners
                            and float(head.get("ctx-grade", head.get("grade", "0")))
                            >= 0.7
                        ):
                            hx = float(box.get("x"))
                            hy = float(box.get("y")) + (float(box.get("h")) - 1) / 2
                            head_staff[int(hx // spacing)].append(
                                (hx, hy, owners[head.get("staff")])
                            )
                    for j, stack in enumerate(stacks):
                        left, right = int(stack.get("left")), int(stack.get("right"))
                        for pi, si, lines, header in staffs:
                            if (pi, index + j) not in self.states:
                                continue
                            clefs, keys = self.states[pi, index + j]
                            if si not in clefs:
                                continue
                            actual = (
                                line_y(lines[4], left) - line_y(lines[0], left)
                            ) / 4
                            local = (
                                actual
                                if 0.58 * spacing < actual < 1.58 * spacing
                                and abs(actual - spacing) > 0.10 * spacing
                                else spacing
                            )
                            row = dict(
                                left=left,
                                right=right,
                                spacing=local,
                                units=spacing,
                                staff=si,
                                lines=lines,
                                base=clefs[si],
                                key=keys.get(si, keys.get(0, 0)),
                                widths=widths,
                                symbols=[],
                                flags=flags,
                                nearby_tuplets=[
                                    (c, x, y)
                                    for c, x, y in system_symbols
                                    if c in (51, 0xE883) and left <= x < right
                                ],
                                page=page,
                                number=num,
                                systems=len(systems),
                                system=system,
                                stack=j,
                                vector=vector,
                                paths=paths,
                            )
                            self.rows[pi, index + j, si] = row
                        for code, x, y in system_symbols:
                            if not left <= x < right or not staffs:
                                continue
                            nearest = min(
                                staffs, key=lambda s: abs(line_y(s[2][2], x) - y)
                            )
                            if (
                                code in HEADS
                                and abs(line_y(nearest[2][2], x) - y) > 3.5 * spacing
                            ):
                                bucket = int(x // spacing)
                                matches = [
                                    staff
                                    for k in range(bucket - 1, bucket + 2)
                                    for hx, hy, staff in head_staff[k]
                                    if abs(x - hx) < 0.42 * spacing
                                    and abs(y - hy) < 0.32 * spacing
                                    and staff[0] == nearest[0]
                                ]
                                if (
                                    len(matches) == 1
                                    and abs(line_y(matches[0][2][2], x) - y)
                                    <= abs(line_y(nearest[2][2], x) - y) + 2.6 * spacing
                                ):
                                    nearest = matches[0]
                            pi, si, lines, header = nearest
                            row = self.rows.get((pi, index + j, si))
                            if not row or abs(line_y(lines[2], x) - y) > 9 * spacing:
                                continue
                            if code in HEADS:
                                if header is not None and x < float(
                                    header.get("stop", "0")
                                ):
                                    continue
                                nearest_position = (
                                    2 * (line_y(lines[4], x) - y) / row["spacing"]
                                )
                                if (
                                    not vector
                                    and abs(nearest_position - round(nearest_position))
                                    > 0.28
                                ):
                                    continue
                            row["symbols"].append((code, x, y))
                            if code in range(0xE510, 0xE520):
                                self.octaves.append((pi, index + j, si, code, x, y))
                    index += len(stacks)
                # 在同一谱表内比较符头大小，允许跨小节线。_Compare head sizes on the same staff, even across barlines.
                for system in systems:
                    grouped = defaultdict(list)
                    rows = [
                        row for row in self.rows.values() if row["system"] is system
                    ]
                    for row in rows:
                        for code, x, y in row["symbols"]:
                            if code in HEADS and (x, y) in widths:
                                grouped[id(row["lines"][0]), code].append(widths[x, y])
                    for row in rows:
                        row["normalWidths"] = {
                            code: median(vals)
                            for code in HEADS
                            if (vals := grouped.get((id(row["lines"][0]), code)))
                        }
        if index != max(len(p.findall("measure")) for p in root.findall("part")):
            self.rows.clear()
            self.octaves.clear()
        else:
            from staff_clefs import staff_clef_positions

            staff_clef_positions(root, self.rows)

    def enrich(self, pi, idx, events, div, ready=()):
        changed = False
        for si in {e.staff for e in events} - set(ready):
            row = self.rows.get((pi, idx, si))
            if row is None or not row["symbols"]:
                continue
            left, s = row["left"], row["spacing"]
            notes = [
                (e, n)
                for e in events
                if e.staff == si
                for n in e.notes
                if n.find("pitch") is not None
            ]
            heads = [
                (c, x, y, pitch_at(row, x, y))
                for c, x, y in row["symbols"]
                if c in HEADS
            ]
            if not notes or not heads:
                continue
            # 每个观测到的符头只匹配一次。_Match each observed notehead only once.
            # 和弦中构成二度的两个音，其符头可能左右错开。_Chord tones a second apart can have horizontally offset heads.
            edges = []
            for ni, (e, n) in enumerate(notes):
                pos = left + float(n.get("default-x", str(e.x))) * row["units"] / 10
                value = diatonic(n.find("pitch"))
                for hi, (code, x, y, expected) in enumerate(heads):
                    if value == expected and abs(x - pos) < 1.5 * s:
                        edges.append(
                            (
                                abs(x - pos)
                                + (0 if note_shape(n) == HEADS[code] else 0.4 * s),
                                ni,
                                hi,
                            )
                        )
            matched, used = {}, set()
            for _, ni, hi in sorted(edges):
                if ni not in matched and hi not in used:
                    matched[ni] = hi
                    used.add(hi)
            if len(matched) < max(
                1, len(notes) * (0.70 if row["vector"] else 0.28)
            ) or len(heads) - len(used) > max(3, 0.28 * len(heads)):
                continue
            # 从原谱读取附点，包括和弦中上下对齐的附点。_Read printed dots, including aligned dots in chords.
            for e in list(events):
                if (
                    e.staff != si
                    or not e.pitch
                    or any(n.find("time-modification") is not None for n in e.notes)
                ):
                    continue
                found = []
                for ni, (owner, n) in enumerate(notes):
                    if owner is not e or ni not in matched:
                        continue
                    code, x, y, _ = heads[matched[ni]]
                    present = any(
                        1.05 * s < dx - x < 2.35 * s and -0.7 * s < dy - y < 0.25 * s
                        for sym, dx, dy in row["symbols"]
                        if sym == 0xE1E7
                    )
                    found.append(present)
                if not found or not all(found) or e.notes[0].find("dot") is not None:
                    continue
                # 相邻声部不能共用同一个谱面附点。_Never assign one printed dot to two adjacent voices.
                if any(
                    other is not e
                    and other.staff == si
                    and abs(other.x - e.x) < 3
                    and other.notes[0].find("dot") is not None
                    for other in events
                ):
                    continue
                length = e.length * F(3, 2)
                if (length * div).denominator != 1:
                    continue
                e.notes = [deepcopy(n) for n in e.notes]
                for n in e.notes:
                    n.find("duration").text = str(int(length * div))
                    reset_length_notation(n, length)
                e.length = length
                changed = True
            for hi, (code, x, y, val) in enumerate(heads):
                if hi in used:
                    continue
                same = [
                    e
                    for ni, (e, n) in enumerate(notes)
                    if ni in matched
                    and abs(heads[matched[ni]][1] - x) < 0.28 * s
                    and HEADS[code] == note_shape(n)
                ]
                group = same[0] if same and all(q is same[0] for q in same) else None
                dots = any(
                    1.05 * s < dx - x < 2.35 * s and -0.7 * s < dy - y < 0.25 * s
                    for sym, dx, dy in row["symbols"]
                    if sym == 0xE1E7
                )
                if group is not None:
                    length, stem = group.length, group.stem
                elif HEADS[code] in ("whole", "half"):
                    length = F(4 if HEADS[code] == "whole" else 2)
                    if dots:
                        length *= F(3, 2)
                    stem = ""
                else:
                    proof = read_stem(row, x, y)
                    if proof is None:
                        continue
                    length, stem = proof
                    if dots:
                        length *= F(3, 2)
                if (length * div).denominator != 1:
                    continue
                octv, degree = divmod(val, 7)
                step = STEPS[degree]
                alter = key_alter(step, row["key"])
                signs = accidental_at(row, x, y)
                if signs:
                    alter = max(signs)[1]
                else:
                    prior = [
                        (e.x, int(n.findtext("pitch/alter", "0")))
                        for e, n in notes
                        if diatonic(n.find("pitch")) == val
                        and left + e.x * row["units"] / 10 < x - 0.5 * s
                    ]
                    if prior:
                        alter = max(prior)[1]
                coord = (x - left) * 10 / row["units"]
                n = ET.Element("note", {"default-x": f"{coord:.2f}"})
                if group is not None:
                    ET.SubElement(n, "chord")
                p = ET.SubElement(n, "pitch")
                ET.SubElement(p, "step").text = step
                if alter:
                    ET.SubElement(p, "alter").text = str(alter)
                ET.SubElement(p, "octave").text = str(octv)
                ET.SubElement(n, "duration").text = str(int(length * div))
                ET.SubElement(n, "voice").text = group.voice if group else "1"
                if (
                    group is not None
                    and group.notes[0].find("time-modification") is not None
                ):
                    for tag in ("type", "dot", "time-modification"):
                        n.extend(
                            deepcopy(child) for child in group.notes[0].findall(tag)
                        )
                else:
                    try:
                        reset_length_notation(n, length)
                    except ValueError:
                        continue
                if stem in ("up", "down"):
                    ET.SubElement(n, "stem").text = stem
                if any(q.find("staff") is not None for e, q in notes):
                    ET.SubElement(n, "staff").text = str(si)
                if group is not None:
                    group.notes = [*group.notes, n]
                else:
                    near = min(events, key=lambda e: abs(e.x - coord))
                    old = (
                        near.old
                        if abs(near.x - coord) < 3.0
                        else near.old + near.length
                        if near.x < coord
                        else max(F(), near.old - length)
                    )
                    events.append(Event([n], si, "1", stem, coord, old, length, True))
                changed = True
        return changed


def read_stem(row, x, y):
    s = row["spacing"]
    with Image.open(row["page"]) as im:
        patch = im.convert("L").crop(
            (round(x - 0.3 * s), round(y - 6 * s), round(x + 1.6 * s), round(y + 6 * s))
        )
    width, height = patch.size
    data = (
        patch.point(lambda v: 255 if v < 155 else 0)
        .transpose(Image.Transpose.TRANSPOSE)
        .tobytes()
    )
    choices = []
    for col in range(width):
        for m in re.finditer(b"\xff+", data[col * height : (col + 1) * height]):
            a, b = m.span()
            if a <= 6 * s + 0.45 * s and b >= 6 * s - 0.45 * s and b - a > 2.1 * s:
                choices.append((b - a, col, a, b))
    if not choices:
        return
    _, col, a, b = max(choices)
    up = 6 * s - a > b - 6 * s
    px, py = x - 0.3 * s + col, y - 6 * s + (a if up else b)
    flags = [
        (code - 0xE240) // 2 + 1
        for code, fx, fy in row["flags"]
        if (code - 0xE240) % 2 == (not up)
        and abs(fx - px) < 0.5 * s
        and abs(fy - py) < 1.6 * s
    ]
    if flags:
        return F(1, 2 ** min(flags)), "up" if up else "down"
    # 无符杠的四分音符须在符干末端两侧留白。_Require gaps on both sides of an unbeamed quarter note’s stem tip.
    with Image.open(row["page"]) as im:
        im = im.convert("L")
        for side in (-1, 1):
            col = im.crop(
                (
                    round(px + side * 0.45 * s),
                    round(py - 1.2 * s),
                    round(px + side * 0.45 * s) + 1,
                    round(py + 1.2 * s),
                )
            ).point(lambda v: 255 if v < 155 else 0)
            if any(
                len(m.group()) >= s * 0.32 for m in re.finditer(b"\xff+", col.tobytes())
            ):
                return
    return F(1), "up" if up else "down"


def short_octave_hook(row, x, y):
    """识别只跨一个起音的八度移位线末端的竖钩。_Detect the end hook of an octave line spanning a single onset."""
    import cv2
    import numpy as np

    s = row["spacing"]
    left, top = round(x + 0.95 * s), round(y - 2.7 * s)
    with Image.open(row["page"]) as page:
        crop = page.convert("L").crop(
            (left, top, round(x + 4.6 * s), round(y + 1.0 * s))
        )
    ink = (np.asarray(crop) < 165).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(ink)
    for i in range(1, count):
        xx, yy, w, h, area = stats[i]
        if not (
            0.65 * s <= w <= 2.5 * s
            and 0.38 * s <= h <= 1.6 * s
            and 0.12 * w * h < area < 0.67 * w * h
        ):
            continue
        mask = labels[yy : yy + h, xx : xx + w] == i
        if mask[:, -max(1, round(0.14 * s)) :].any(axis=1).sum() < 0.86 * h:
            continue
        edge = max(1, round(0.15 * s))
        upper, lower = mask[:edge].sum(axis=1).max(), mask[-edge:].sum(axis=1).max()
        if max(upper, lower) >= 0.88 * w and min(upper, lower) < 0.4 * w:
            return (1 if upper > lower else -1), left + int(xx + w)


def octave_range(root, evidence):
    """按可见的八度移位线确定范围。_Use the visible octave line to determine its span.
    开头的 8 若无范围标记，须注明推断结果为暂定。_Flag any inferred span for a lone initial 8 as tentative.
    """
    applied = []
    for pi, idx, si, code, x, y in evidence.octaves:
        if code != 0xE510:
            continue
        row = evidence.rows[pi, idx, si]
        s = row["spacing"]
        short = short_octave_hook(row, x, y)
        if short:
            way, end = short
            candidates = []
            for (p, m, staff), other in evidence.rows.items():
                if m != idx or other["system"] is not row["system"]:
                    continue
                distance = way * (line_y(other["lines"][0 if way > 0 else 4], x) - y)
                if 0 < distance < 14 * s and any(
                    c in HEADS and x - s <= xx <= end + 0.4 * s
                    for c, xx, yy in other["symbols"]
                ):
                    candidates.append((distance, p, staff, other))
            if candidates:
                _, pi, si, row = min(candidates, key=lambda item: item[0])
            else:
                short = None
        part = root.findall("part")[pi]
        bars = part.findall("measure")
        if part.find(".//octave-shift") is not None:
            continue
        direction = (
            1
            if y < line_y(row["lines"][0], x)
            else -1
            if y > line_y(row["lines"][4], x)
            else 0
        )
        if not direction:
            continue
        ytop, ybottom = sorted((round(y - 2 * s), round(y + s)))
        right = max(
            r["right"]
            for k, r in evidence.rows.items()
            if k[0] == pi and k[2] == si and r["system"] is row["system"]
        )
        with Image.open(row["page"]) as im:
            crop = (
                im.convert("L")
                .crop((round(x + s), ytop, right, ybottom))
                .point(lambda v: 255 if v < 145 else 0)
            )
        terminal = short[1] if short else None
        for i in range(crop.height):
            level = ytop + i
            if (
                direction > 0
                and level > line_y(row["lines"][0], x) - 0.5 * s
                or direction < 0
                and level < line_y(row["lines"][4], x) + 0.5 * s
            ):
                continue
            runs = [
                m.span()
                for m in re.finditer(
                    b"\xff{4,}", crop.crop((0, i, crop.width, i + 1)).tobytes()
                )
                if m.end() - m.start() >= s * 0.6
            ]
            if not runs or runs[0][0] > 1.4 * s:
                continue
            end = runs[0][1]
            for a, b in runs[1:]:
                if a - end > 2.6 * s:
                    break
                end = b
            if end > 3.5 * s:
                terminal = max(terminal or 0, x + s + end)
        tentative = terminal is None
        if tentative:
            first = bars[idx].find("note")
            if not (
                idx == 0
                and len(root.findall("part")) == 1
                and len(evidence.octaves) == 1
                and row["systems"] == 1
                and len(row["system"].findall("part/staff")) == 1
                and first is not None
                and first.find("rest") is not None
                and abs(
                    row["left"]
                    + float(first.get("default-x", "-1000")) * row["units"] / 10
                    - x
                )
                < 1.65 * s
            ):
                continue
            terminal = right
        chosen = []
        div = 1
        for mi, bar in enumerate(bars):
            div = int(bar.findtext("attributes/divisions", str(div)))
            r = evidence.rows.get((pi, mi, si))
            if not r or r["system"] is not row["system"]:
                continue
            cursor = start = F()
            for n in bar:
                dur = F(int(n.findtext("duration", "0")), div)
                if n.tag in {"backup", "forward"}:
                    cursor += dur * (-1 if n.tag == "backup" else 1)
                if n.tag != "note":
                    continue
                if n.find("chord") is None:
                    start = cursor
                    cursor += dur
                if (
                    n.find("pitch") is None
                    or int(n.findtext("staff", "1")) != si
                    or not n.get("default-x")
                ):
                    continue
                pos = r["left"] + float(n.get("default-x")) * r["units"] / 10
                if x - s <= pos <= terminal + 0.4 * s:
                    chosen.append((mi, start, start + dur, n))
        if not chosen:
            continue
        # MusicXML 记录实音八度。_MusicXML stores the sounding octave.
        # 八度移位指示保留原谱音区。_The octave-shift directive preserves the printed register.
        for _, _, _, n in chosen:
            octv = n.find("pitch/octave")
            octv.text = str(int(octv.text) + direction)
        first = min(chosen, key=lambda t: (t[0], t[1]))
        last = max(chosen, key=lambda t: (t[0], t[2]))
        for stop, (mi, start, end, n) in ((False, first), (True, last)):
            bar = bars[mi]
            reference = end if stop else start
            div = 1
            for b in bars[: mi + 1]:
                div = int(b.findtext("attributes/divisions", str(div)))
            mark = ET.Element(
                "direction", placement="above" if direction > 0 else "below"
            )
            node = ET.SubElement(mark, "direction-type")
            ET.SubElement(
                node,
                "octave-shift",
                type="stop" if stop else "down" if direction > 0 else "up",
                size="8",
                number="1",
            )
            cursor = F()
            if stop:
                for child in bar:
                    if (
                        child.tag in {"note", "backup", "forward"}
                        and child.find("chord") is None
                    ):
                        cursor += F(int(child.findtext("duration", "0")), div) * (
                            -1 if child.tag == "backup" else 1
                        )
                pos = next(
                    (
                        j
                        for j, c in enumerate(bar)
                        if c.tag == "barline" and c.get("location", "right") == "right"
                    ),
                    len(bar),
                )
            else:
                pos = next(
                    (
                        j
                        for j, c in enumerate(bar)
                        if c.tag in {"note", "backup", "forward"}
                    ),
                    len(bar),
                )
            if reference != cursor:
                ET.SubElement(mark, "offset").text = str(
                    int((reference - cursor) * div)
                )
            if len(row["system"].findall("part/staff")) > 1:
                ET.SubElement(mark, "staff").text = str(si)
            bar.insert(pos, mark)
        applied.append(
            dict(
                page=row["number"],
                staff=si,
                first=first[0] + 1,
                last=last[0] + 1,
                notes=len(chosen),
                provisional=tentative,
                octaves=direction,
            )
        )
    return applied


def ensure_tuplet_divisions(root, evidence):
    if not any(
        c in (51, 0xE883)
        for row in evidence.rows.values()
        for c, x, y in row["symbols"]
    ):
        return
    if all(int(n.text) % 3 == 0 for n in root.findall(".//divisions")):
        return
    for p in root.findall("part"):
        for bar in p.findall("measure"):
            for tag in (
                "attributes/divisions",
                "note/duration",
                "backup/duration",
                "forward/duration",
                "direction/offset",
                "harmony/offset",
            ):
                for n in bar.findall(tag):
                    n.text = str(int(n.text) * 3)
            for n in bar.findall("note"):
                for a in ("attack", "release"):
                    if a in n.attrib:
                        n.set(a, str(float(n.get(a)) * 3))


def insert_before(note, child, tags):
    note.insert(
        next((i for i, c in enumerate(note) if c.tag in tags), len(note)), child
    )


def written_note(n, spec, div, as_chord, staff, staff_needed):
    for q in n.findall("chord"):
        n.remove(q)
    if as_chord:
        n.insert(0, ET.Element("chord"))
    duration = n.find("duration")
    if spec.get("grace"):
        if duration is not None:
            n.remove(duration)
        n.insert(0, ET.Element("grace", {"slash": "yes"} if spec.get("slash") else {}))
    else:
        if duration is None:
            duration = ET.Element("duration")
            insert_before(
                n,
                duration,
                {
                    "tie",
                    "instrument",
                    "voice",
                    "type",
                    "dot",
                    "accidental",
                    "time-modification",
                    "stem",
                    "staff",
                    "beam",
                    "notations",
                    "lyric",
                },
            )
        duration.text = str(int(spec["length"] * div))
    voice = n.find("voice")
    if voice is None:
        voice = ET.Element("voice")
        insert_before(
            n,
            voice,
            {
                "type",
                "dot",
                "accidental",
                "time-modification",
                "stem",
                "staff",
                "beam",
                "notations",
                "lyric",
            },
        )
    old_beams = (
        [deepcopy(b) for b in n.findall("beam")]
        if n.find("time-modification") is None and "tuple" not in spec
        else []
    )
    old_type = n.findtext("type")
    reset_length_notation(n, spec["base"] * (F(3, 2) if spec["dotted"] else 1))
    if old_type == n.findtext("type"):
        for b in old_beams:
            insert_before(n, b, {"notations", "lyric", "play", "listen"})
    if spec.get("primaryBeam") and not as_chord:
        beam = ET.Element("beam", number="1")
        beam.text = spec["primaryBeam"]
        insert_before(n, beam, {"notations", "lyric", "play", "listen"})
    if "tuple" in spec:
        t = ET.Element("time-modification")
        ET.SubElement(t, "actual-notes").text = "3"
        ET.SubElement(t, "normal-notes").text = "2"
        insert_before(
            n,
            t,
            {
                "stem",
                "notehead",
                "staff",
                "beam",
                "notations",
                "lyric",
                "play",
                "listen",
            },
        )
        if not as_chord and spec["tuple"] in (0, 2):
            no = n.find("notations")
            if no is None:
                no = ET.Element("notations")
                insert_before(n, no, {"lyric", "play", "listen"})
            bracket = ET.SubElement(
                no, "tuplet", type="start" if spec["tuple"] == 0 else "stop", number="1"
            )
            if spec.get("primaryBeam") and spec["tuple"] == 0:
                bracket.set("bracket", "no")
                if spec.get("hideTupletNumber"):
                    bracket.set("show-number", "none")
    if spec["stem"] in ("up", "down") and spec["heads"]:
        stem = n.find("stem")
        if stem is None:
            stem = ET.Element("stem")
            insert_before(n, stem, {"notehead", "staff", "beam", "notations", "lyric"})
        stem.text = spec["stem"]
    if staff_needed and n.find("staff") is None:
        q = ET.Element("staff")
        q.text = str(staff)
        insert_before(n, q, {"beam", "notations", "lyric", "play", "listen"})
    return voice


def accidental_at(row, x, y):
    spacing = row["spacing"]
    symbols = row["symbols"]
    signs = [
        (ax, ACC[c])
        for c, ax, ay in symbols
        if c in ACC
        and abs(ay - y) < 0.25 * spacing
        and 0.1 * spacing < x - ax < 3.6 * spacing
        and not any(
            k in HEADS and ax < hx < x - 0.48 * spacing and abs(y - hy) < 0.25 * spacing
            for k, hx, hy in symbols
        )
    ]
    # 位图匹配时，重降号右半边也会命中降号模板。_The right half of a double flat also matches the flat bitmap template.
    return [
        (ax, alt)
        for ax, alt in signs
        if alt != -1
        or not any(
            other == -2 and -0.2 * spacing <= ax - bx < 1.2 * spacing
            for bx, other in signs
        )
    ]


def printed_events(row, old, meter, div):
    specs = physical_lane(row, old, meter)
    if not specs or any((g["length"] * div).denominator != 1 for g in specs):
        return None
    s, left = row["spacing"], row["left"]
    seen = [(e, n) for e in old for n in e.notes]
    used = set()
    new = []
    carry = {}
    explicit_signs = {}
    corrected_pitches = {}
    time = F()
    changed = False
    for spec in specs:
        time = spec["on"]
        heads = spec["heads"]
        notes = []
        for i, head in enumerate(heads or [None]):
            x = head["x"] if head else spec["x"]
            nearby = []
            for j, (e, n) in enumerate(seen):
                if j in used or (head is None) != (n.find("rest") is not None):
                    continue
                if head and diatonic(n.find("pitch")) != head["value"]:
                    continue
                gap = abs(
                    left + float(n.get("default-x", str(e.x))) * row["units"] / 10 - x
                )
                if gap < 1.5 * s:
                    nearby.append((gap, j))
            if nearby:
                _, j = min(nearby)
                used.add(j)
                event, node = seen[j]
                n = deepcopy(node)
                if event.old != time or event.length != spec["length"]:
                    changed = True
            else:
                n = ET.Element(
                    "note", {"default-x": f"{(x - left) * 10 / row['units']:.2f}"}
                )
                if head:
                    val = head["value"]
                    octv, degree = divmod(val, 7)
                    step = STEPS[degree]
                    signs = accidental_at(row, x, head["y"])
                    alter = (
                        max(signs)[1]
                        if signs
                        else carry.get(val, key_alter(step, row["key"]))
                    )
                    pitch = ET.SubElement(n, "pitch")
                    ET.SubElement(pitch, "step").text = step
                    if alter:
                        ET.SubElement(pitch, "alter").text = str(alter)
                    ET.SubElement(pitch, "octave").text = str(octv)
                else:
                    ET.SubElement(n, "rest")
                changed = True
            if head:
                val = head["value"]
                signs = accidental_at(row, x, head["y"])
                lane = (val, spec.get("voice", n.findtext("voice", "1")))
                if signs:
                    explicit_signs[lane] = max(signs)[1]
                    if val in corrected_pitches:
                        corrected_pitches[val] = explicit_signs[lane]
                elif (
                    row["vector"]
                    and n.find("accidental") is not None
                    and any(
                        c in ACC
                        and 0.26 * s < abs(ay - head["y"]) < 0.73 * s
                        and 0.1 * s < x - ax < 1.8 * s
                        for c, ax, ay in row["symbols"]
                    )
                ):
                    # 识谱时可能误将同一变音记号分给相邻和弦音。_OMR can misassign one accidental to two chord tones.
                    n.remove(n.find("accidental"))
                    explicit_signs[lane] = carry.get(
                        val, key_alter(n.findtext("pitch/step"), row["key"])
                    )
                    corrected_pitches[val] = explicit_signs[lane]
                    changed = True
                if val in corrected_pitches and not signs:
                    explicit_signs[lane] = corrected_pitches[val]
                if lane in explicit_signs:
                    p = n.find("pitch")
                    alter = explicit_signs[lane]
                    tag = p.find("alter")
                    if int(p.findtext("alter", "0")) != alter:
                        changed = True
                        if tag is None:
                            tag = ET.Element("alter")
                            p.insert(1, tag)
                        tag.text = str(alter)
                    if signs or n.find("accidental") is not None:
                        accidental = n.find("accidental")
                        if accidental is None:
                            accidental = ET.Element("accidental")
                            insert_before(
                                n,
                                accidental,
                                {
                                    "time-modification",
                                    "stem",
                                    "staff",
                                    "beam",
                                    "notations",
                                    "lyric",
                                },
                            )
                            changed = True
                        accidental.text = {
                            -2: "flat-flat",
                            -1: "flat",
                            0: "natural",
                            1: "sharp",
                            2: "double-sharp",
                        }[alter]
                carry[val] = int(n.findtext("pitch/alter", "0"))
            if (
                i == 0
                and spec.get("primaryBeam")
                and n.findtext("beam[@number='1']") != spec["primaryBeam"]
            ):
                changed = True
            v = written_note(
                n,
                spec,
                div,
                i != 0,
                row["staff"],
                row["staff"] > 1 or any(q.find("staff") is not None for _, q in seen),
            )
            if "voice" in spec:
                v.text = str(spec["voice"] + (row["staff"] - 1) * 4)
            elif not v.text:
                v.text = str(1 + (row["staff"] - 1) * 4)
            notes.append(n)
        e = Event(
            notes,
            row["staff"],
            notes[0].findtext("voice", "1"),
            notes[0].findtext("stem", ""),
            (spec["x"] - left) * 10 / row["units"],
            time,
            spec["length"],
            bool(heads),
        )
        e.physical = time
        e.printed_voice = spec.get("voice")
        new.append(e)
        time += spec["length"]
    unmatched = [
        (e, n)
        for j, (e, n) in enumerate(seen)
        if j not in used and n.find("pitch") is not None
    ]
    if unmatched:
        heads = [h for spec in specs for h in spec["heads"]]
        if (
            not row["vector"]
            or len(used) < 0.6 * len(seen)
            or any(
                not any(
                    abs(
                        left
                        + float(n.get("default-x", str(e.x))) * row["units"] / 10
                        - h["x"]
                    )
                    < 1.5 * s
                    for h in heads
                )
                for e, n in unmatched
            )
        ):
            return None
        changed = True
    return new, changed


def distinct_dots(root, evidence):
    """消除附点的重复计数，保持下一个起音的时点。_Remove duplicate dot counts without moving the next onset."""
    from staff_alignment import read_bar, rewrite
    from exchange import TYPES

    edits = []
    for pi, part in enumerate(root.findall("part")):
        div = 1
        for mi, bar in enumerate(part.findall("measure")):
            div = int(bar.findtext("attributes/divisions", str(div)))
            events = read_bar(bar, div, pi)
            if not events:
                continue
            changed = False
            for si in {e.staff for e in events}:
                row = evidence.rows.get((pi, mi, si))
                if not row or not row["vector"]:
                    continue
                s = row["spacing"]
                u = row["units"]
                seen = [
                    (e, n) for e in events if e.staff == si and e.pitch for n in e.notes
                ]
                heads = [
                    (
                        x,
                        y,
                        pitch_at(row, x, y),
                    )
                    for c, x, y in row["symbols"]
                    if c in HEADS
                ]
                dots = [(x, y) for c, x, y in row["symbols"] if c == 0xE1E7]
                near = {}
                for j, (x, y, val) in enumerate(heads):
                    pos = [
                        (
                            abs(
                                row["left"]
                                + float(n.get("default-x", str(e.x))) * u / 10
                                - x
                            ),
                            i,
                        )
                        for i, (e, n) in enumerate(seen)
                        if diatonic(n.find("pitch")) == val
                    ]
                    if pos and min(pos)[0] < 0.40 * s:
                        near[j] = min(pos)[1]
                owned = defaultdict(list)
                for dx, dy in dots:
                    possible = [
                        (abs((dx - x) / s - 1.65) + abs(dy - y) / s, j)
                        for j, (x, y, val) in enumerate(heads)
                        if 0.85 * s < dx - x < 3.75 * s and abs(dy - y) < 0.72 * s
                    ]
                    if possible:
                        _, j = min(possible)
                        if j in near:
                            owned[near[j]].append(dx)
                for owner in {id(e): e for e, n in seen}.values():
                    notes = [(i, n) for i, (e, n) in enumerate(seen) if e is owner]
                    old = len(notes[0][1].findall("dot"))
                    if old == 0 or any(
                        n.find("time-modification") is not None for _, n in notes
                    ):
                        continue
                    duplicate = False
                    for j, i in near.items():
                        if not any(k == i for k, n in notes):
                            continue
                        x, y, val = heads[j]
                        if any(
                            jj != j
                            and jj in near
                            and near[jj] != i
                            and val == v
                            and 0.12 * s < abs(x - x2) < 0.65 * s
                            for jj, (x2, y2, v) in enumerate(heads)
                        ):
                            duplicate = True
                            break
                    if old <= 1 and not duplicate:
                        continue
                    if not all(i in near.values() for i, n in notes):
                        continue
                    counts = []
                    for i, n in notes:
                        xs = []
                        for x in sorted(owned[i]):
                            if not xs or x - xs[-1] > 0.32 * s:
                                xs.append(x)
                        counts.append(len(xs))
                    ndots = max(counts, default=0)
                    if ndots >= old or old > 1 and ndots == 0:
                        continue
                    base = TYPES.get(notes[0][1].findtext("type"))
                    if not base:
                        continue
                    length = F(base) * (2 - F(1, 2**ndots))
                    if length >= owner.length or (length * div).denominator != 1:
                        continue
                    owner.notes = [deepcopy(n) for _, n in notes]
                    for n in owner.notes:
                        n.find("duration").text = str(int(length * div))
                        for dot in n.findall("dot")[ndots:]:
                            n.remove(dot)
                    owner.length = length
                    changed = True
            if changed:
                for j, e in enumerate(events):
                    e.column = j
                if rewrite(
                    bar, events, {j: e.old for j, e in enumerate(events)}, div, True
                ):
                    edits.append((pi + 1, mi + 1))
    return edits
