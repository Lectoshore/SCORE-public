"""按各行谱表上音符的横向位置校准谱号变更。_Align clef changes with note positions along each printed staff."""

import xml.etree.ElementTree as ET
from exchange import STEPS, key_alter
from staff_evidence import ACC, HEADS, accidental_at, diatonic, line_y, pitch_at

CLEFS = {0xE050: "G", 0xE05C: "C", 0xE062: "F"}
REFERENCE = {"G": 32, "C": 28, "F": 24}


def base(clef):
    sign, line = clef
    return REFERENCE[sign] - 2 * (line - 1)


def marks(row):
    found = []
    for code, x, y in row["symbols"]:
        if code not in CLEFS:
            continue
        gap = (line_y(row["lines"][4], x) - line_y(row["lines"][0], x)) / 4
        if gap <= 0:
            continue
        position = 1 + (line_y(row["lines"][4], x) - y) / gap
        line = round(position)
        if 1 <= line <= 5 and abs(position - line) < 0.22:
            found.append((x, (CLEFS[code], line)))
    return sorted(found)


def match_scan_clefs(series, positions, templates):
    import cv2
    import numpy as np

    for row, found in zip(series, positions):
        if row["vector"]:
            continue
        spacing = row["spacing"]
        ink = row["paths"].ink
        for original, sign, pattern, origin in templates:
            ratio = spacing / original
            if not 0.8 <= ratio <= 1.25:
                continue
            sample = cv2.resize(
                pattern, None, fx=ratio, fy=ratio, interpolation=cv2.INTER_NEAREST
            )
            left, right = row["left"], row["right"]
            line = row["lines"][5 - sign[1]]
            ends = [line_y(line, x) - origin * ratio for x in (left, right)]
            top = max(0, round(min(ends) - 0.38 * spacing))
            bottom = min(
                ink.shape[0], round(max(ends) + 0.38 * spacing) + sample.shape[0] + 1
            )
            strip = ink[top:bottom, left : min(ink.shape[1], right + sample.shape[1])]
            if any(a > b for a, b in zip(sample.shape, strip.shape)):
                continue
            result = cv2.matchTemplate(strip, sample, cv2.TM_CCOEFF_NORMED)
            yy, xx = np.nonzero(
                (result >= 0.90)
                & (result == cv2.dilate(result, np.ones((3, 3), np.uint8)))
            )
            for iy, ix in zip(yy, xx):
                x = int(ix) + left
                if (
                    x < right
                    and abs(top + int(iy) + origin * ratio - line_y(line, x))
                    <= 0.33 * spacing
                    and not any(abs(x - at) < 1.1 * spacing for at, _ in found)
                ):
                    found.append((x, sign))
        found.sort()


def staff_clef_positions(root, rows):
    for pi, part in enumerate(root.findall("part")):
        if part.find(".//clef-octave-change") is not None:
            continue
        staffs = {k[2] for k in rows if k[0] == pi}
        if len(staffs) < 2:
            continue
        for si in staffs:
            series = [
                rows.get((pi, mi, si)) for mi in range(len(part.findall("measure")))
            ]
            if any(row is None for row in series):
                continue
            positions = []
            templates = {}
            for row in series:
                if row["vector"]:
                    positions.append(marks(row))
                    continue
                native_part = row["system"].find(f"part[@id='{pi + 1}']")
                staff = native_part.findall("staff")[si - 1]
                seen = []
                for c in row["system"].findall("sig/inters/clef"):
                    shape = c.get("shape", "").removesuffix("_SMALL")
                    if c.get("staff") != staff.get("id") or shape not in {
                        "G_CLEF",
                        "C_CLEF",
                        "F_CLEF",
                    }:
                        continue
                    box = c.find("bounds")
                    if box is None or c.get("pitch") is None:
                        continue
                    x = float(box.get("x"))
                    line = 3 - float(c.get("pitch")) / 2
                    if (
                        line.is_integer()
                        and 1 <= line <= 5
                        and row["left"] <= x < row["right"]
                    ):
                        sign = (shape[0], int(line))
                        seen.append((x, sign))
                        sp = row["spacing"]
                        xx, yy, w, h = (int(box.get(k)) for k in ("x", "y", "w", "h"))
                        key = (sign, round(h / sp * 2))
                        if (
                            len(templates) < 12
                            and key not in templates
                            and 2 * sp < h < 9 * sp
                            and 0.7 * sp < w < 4 * sp
                        ):
                            ink = row["paths"].ink
                            if (
                                0 <= xx < xx + w <= ink.shape[1]
                                and 0 <= yy < yy + h <= ink.shape[0]
                            ):
                                templates[key] = (
                                    sp,
                                    sign,
                                    ink[yy : yy + h, xx : xx + w].copy(),
                                    line_y(row["lines"][5 - sign[1]], x) - yy,
                                )
                positions.append(sorted(seen))
            if len({sign for seen in positions for _, sign in seen}) < 2:
                continue
            if templates:
                match_scan_clefs(series, positions, templates.values())
            current = series[0]["base"]
            for row, seen in zip(series, positions):
                row["startingBase"] = current
                row["clefMarks"] = seen
                row["positionClefs"] = [(x, base(sign)) for x, sign in seen]
                if seen:
                    current = base(seen[-1][1])


def check_clef_pitches(bar, row, declared):
    """若仅谱号有误，修正音高时保留节奏和记号。_For clef-only pitch errors, keep the rhythm and markings."""
    si, spacing = row["staff"], row["spacing"]
    heads = [(x, y, pitch_at(row, x, y)) for c, x, y in row["symbols"] if c in HEADS]
    edges = []
    for n in bar:
        if n.tag == "attributes":
            for c in n.findall("clef"):
                if int(c.get("number", "1")) == si and c.findtext("sign") in REFERENCE:
                    declared = base((c.findtext("sign"), int(c.findtext("line"))))
        pitch = n.find("pitch")
        if (
            pitch is None
            or declared is None
            or n.get("default-x") is None
            or int(n.findtext("staff", "1")) != si
        ):
            continue
        pos = row["left"] + float(n.get("default-x")) * row["units"] / 10
        val = diatonic(pitch)
        for i, (x, y, printed) in enumerate(heads):
            if abs(x - pos) > 0.64 * spacing:
                continue
            clef = row["startingBase"]
            for at, updated in row["positionClefs"]:
                if at <= x:
                    clef = updated
            if printed == val or printed == val + clef - declared:
                edges.append((printed != val, abs(pos - x), i, n, pitch))
    seen, used = set(), set()
    corrected = False
    for change, _, i, n, pitch in sorted(edges, key=lambda e: e[:3]):
        if n in seen or i in used:
            continue
        seen.add(n)
        used.add(i)
        if not change:
            continue
        corrected = True
        x, y, val = heads[i]
        octave, degree = divmod(val, 7)
        step = STEPS[degree]
        signs = accidental_at(row, x, y)
        alter = max(signs)[1] if signs else key_alter(step, row["key"])
        pitch.find("step").text = step
        pitch.find("octave").text = str(octave)
        tag = pitch.find("alter")
        if alter and tag is None:
            tag = ET.Element("alter")
            pitch.insert(1, tag)
        if alter:
            tag.text = str(alter)
        elif tag is not None:
            pitch.remove(tag)
    return declared, corrected


def apply_grand_staff_clefs(bars, rows, pi):
    """各谱表在新谱号后的首个音符处写入变更。_Apply each clef change at the next note on its own staff."""
    current = {}
    declared = {}
    active = {}
    changes = []
    for (part_no, idx, si), row in rows.items():
        if part_no == pi and "clefMarks" in row:
            active.setdefault(idx, []).append(si)
    for mi, bar in enumerate(bars):
        for si in sorted(active.get(mi, ())):
            row = rows[pi, mi, si]
            declared[si], corrected = check_clef_pitches(bar, row, declared.get(si))
            if corrected:
                changes.append((pi + 1, mi + 1))
            old = [
                (attr, c)
                for attr in bar.findall("attributes")
                for c in attr.findall("clef")
                if int(c.get("number", "1")) == si
            ]
            if si not in current and old:
                c = old[0][1]
                current[si] = c.findtext("sign"), int(c.findtext("line"))
                old = old[1:]
            for attr, c in old:
                attr.remove(c)
                if not len(attr):
                    bar.remove(attr)
            for x, sign in row["clefMarks"]:
                if current.get(si) == sign:
                    continue
                notes = [
                    (row["left"] + float(n.get("default-x")) * row["units"] / 10, j)
                    for j, n in enumerate(bar)
                    if n.tag == "note"
                    and n.get("default-x") is not None
                    and n.get("print-object") != "no"
                    and n.find("chord") is None
                    and int(n.findtext("staff", "1")) == si
                ]
                index = min(
                    ((pos, j) for pos, j in notes if pos >= x), default=(None, None)
                )[1]
                if index is None:
                    index = next(
                        (
                            j
                            for j, n in enumerate(bar)
                            if n.tag == "barline"
                            and n.get("location", "right") == "right"
                        ),
                        len(bar),
                    )
                attr = ET.Element("attributes")
                c = ET.SubElement(attr, "clef", number=str(si))
                ET.SubElement(c, "sign").text = sign[0]
                ET.SubElement(c, "line").text = str(sign[1])
                bar.insert(index, attr)
                current[si] = sign
                changes.append((pi + 1, mi + 1))
    return changes


def apply_clefs(root, evidence):
    changed = []
    for pi, part in enumerate(root.findall("part")):
        bars = part.findall("measure")
        if (
            part.find(".//clef-octave-change") is not None
            or part.find(".//octave-shift") is not None
        ):
            continue
        if any(c not in ("0", "1") for c in (n.text for n in part.findall(".//staff"))):
            changed.extend(apply_grand_staff_clefs(bars, evidence.rows, pi))
            continue
        rows = [evidence.rows.get((pi, i, 1)) for i in range(len(bars))]
        visible = [marks(row) if row and row["vector"] else [] for row in rows]
        if len({sign for seen in visible for x, sign in seen}) < 2 or any(
            row is None for row in rows
        ):
            continue
        engraved = declared = None
        for mi, (bar, row, signs) in enumerate(zip(bars, rows, visible)):
            if not row["vector"]:
                continue
            if bar.find("backup") is not None:
                if signs:
                    engraved = signs[-1][1]
                for c in bar.findall("attributes/clef"):
                    declared = (c.findtext("sign"), int(c.findtext("line")))
                continue
            before = engraved
            seen = {}
            changes = []
            nodes = list(bar)
            old_clefs = []
            for node in nodes:
                if node.tag == "attributes":
                    c = node.find("clef")
                    if c is not None:
                        if c.findtext("sign") not in REFERENCE:
                            break
                        declared = (c.findtext("sign"), int(c.findtext("line")))
                        old_clefs.append((node, c))
                        if engraved is None:
                            engraved = declared
                if (
                    node.tag != "note"
                    or node.get("print-object") == "no"
                    or node.get("default-x") is None
                ):
                    continue
                pos = row["left"] + float(node.get("default-x")) * row["units"] / 10
                while signs and signs[0][0] < pos + 0.12 * row["spacing"]:
                    _, new = signs.pop(0)
                    if new != engraved:
                        changes.append((node, new))
                        engraved = new
                pt = node.find("pitch")
                if pt is None or engraved is None or declared is None:
                    continue
                value = diatonic(pt)
                if declared != engraved:
                    val = value + base(engraved) - base(declared)
                    octv, i = divmod(val, 7)
                    step = STEPS[i]
                    s = row["spacing"]
                    nearby = [
                        (abs(x - pos), x, y)
                        for c, x, y in row["symbols"]
                        if c in HEADS
                        and abs(pos - x) < 1.6 * s
                        and round(
                            2
                            * (line_y(row["lines"][4], x) - y)
                            / (
                                (
                                    line_y(row["lines"][4], x)
                                    - line_y(row["lines"][0], x)
                                )
                                / 4
                            )
                        )
                        + base(engraved)
                        == val
                    ]
                    if not nearby:
                        continue
                    _, x, y = min(nearby)
                    acc = [
                        (ax, ACC[c])
                        for c, ax, ay in row["symbols"]
                        if c in ACC
                        and abs(ay - y) < 0.22 * s
                        and 0.1 * s < x - ax < 2.25 * s
                    ]
                    alter = (
                        max(acc)[1]
                        if acc
                        else seen.get(val, key_alter(step, row["key"]))
                    )
                    pt.find("step").text = step
                    pt.find("octave").text = str(octv)
                    alt = pt.find("alter")
                    if alter and alt is None:
                        alt = ET.Element("alter")
                        pt.insert(1, alt)
                    if alter:
                        alt.text = str(alter)
                    elif alt is not None:
                        pt.remove(alt)
                    seen[val] = alter
                    if node.find("accidental") is not None:
                        node.remove(node.find("accidental"))
                    changed.append((pi + 1, mi + 1))
                else:
                    seen[value] = int(pt.findtext("alter", "0"))
            else:
                for _, new in signs:
                    if new != engraved:
                        changes.append((None, new))
                        engraved = new
                if before is None and old_clefs:
                    # 首个谱号及之前的调号、拍号顺序已正确。_The initial clef, key and meter are already in order.
                    old_clefs = old_clefs[1:]
                for attr, c in old_clefs:
                    attr.remove(c)
                    if len(attr) == 0:
                        bar.remove(attr)
                for target, (sign, line) in changes:
                    attr = ET.Element("attributes")
                    clef = ET.SubElement(attr, "clef")
                    ET.SubElement(clef, "sign").text = sign
                    ET.SubElement(clef, "line").text = str(line)
                    i = (
                        list(bar).index(target)
                        if target is not None
                        else next(
                            (j for j, q in enumerate(bar) if q.tag == "barline"),
                            len(bar),
                        )
                    )
                    bar.insert(i, attr)
    return sorted(set(changed))
