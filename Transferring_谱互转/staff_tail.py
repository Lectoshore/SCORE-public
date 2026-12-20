"""补回识谱时漏掉的末尾短谱表。_Recover short final staves omitted by the recognition engine."""

from collections import defaultdict
from fractions import Fraction
import xml.etree.ElementTree as ET
from staff_alignment import rewrite
from staff_evidence import HEADS, line_y, printed_events
from staff_clefs import CLEFS, base


def recover_tail(root, evidence):
    if len(root.findall("part")) != 1 or not evidence.rows:
        return []
    if evidence.last_vector is None:
        return recover_short_scan(root.find("part"), evidence)
    symbols, paths, widths, page, num = evidence.last_vector
    rows = [r for r in evidence.rows.values() if r["number"] == num]
    if not rows or any(r["staff"] != 1 for r in rows):
        return []
    last_y = max(line_y(r["lines"][-1], r["left"]) for r in rows)
    inherited = rows[-1]
    spacing = inherited["spacing"]
    part = root.find("part")
    div = 1
    meter = None
    for bar in part.findall("measure"):
        div = int(bar.findtext("attributes/divisions", str(div)))
        beats, unit = (
            bar.findtext("attributes/time/beats"),
            bar.findtext("attributes/time/beat-type"),
        )
        if beats and unit and beats.isdigit() and unit.isdigit():
            meter = Fraction(4 * int(beats), int(unit))
    if not meter:
        return []
    groups = defaultdict(list)
    for a, b, y in paths.horizontals:
        if y > last_y + 3.75 * spacing and b - a >= 6 * spacing:
            groups[round(a), round(b)].append(y)
    marks = []
    for (a, b), levels in groups.items():
        levels = sorted(set(round(y, 1) for y in levels))
        for i in range(len(levels) - 4):
            five = levels[i : i + 5]
            space = (five[4] - five[0]) / 4
            if not 0.84 * spacing < space < 1.16 * spacing or any(
                abs(q - five[0] - j * space) > 0.12 * space for j, q in enumerate(five)
            ):
                continue
            marks.append((five[0], a, b, five, space))
    planned = []
    real_base = None
    last_top = None
    for top, a, b, levels, s in sorted(marks):
        ink = [
            (c, x, y)
            for c, x, y in symbols
            if a <= x < b and top - 6 * s < y < levels[-1] + 6 * s
        ]
        clefs = [
            (x, c, round(1 + (levels[-1] - y) / s)) for c, x, y in ink if c in CLEFS
        ]
        if clefs:
            if len(clefs) != 1:
                return []
            x, c, line = clefs[0]
            if not 1 <= line <= 5:
                return []
            real_base = base((CLEFS[c], line))
            if real_base != inherited["base"]:
                return []
            # 漏识谱行的首音前须重现上行调号。_The missing system must repeat the key before its first pitched note.
            first = min(
                (x for c, x, y in ink if c in HEADS or 0xE4E3 <= c <= 0xE4EB), default=b
            )
            signs = [c for c, xx, y in ink if x < xx < first and c in (0xE260, 0xE262)]
            if len(signs) != abs(inherited["key"]) or any(
                c != (0xE262 if inherited["key"] > 0 else 0xE260) for c in signs
            ):
                return []
        if not clefs and (last_top is None or abs(top - last_top) > 0.15 * s):
            return []
        if real_base is None:
            return []
        stafflines = []
        for y in levels:
            ln = ET.Element("line")
            for x in (a, b):
                ET.SubElement(ln, "point", x=str(x), y=str(y))
            stafflines.append(ln)
        row = dict(
            inherited,
            left=a,
            right=b,
            path=page,
            number=num,
            spacing=s,
            symbols=ink,
            lines=stafflines,
            base=real_base,
            widths=widths,
            paths=paths,
            printedPartial=True,
            system=ET.Element("system"),
        )
        built = printed_events(row, [], meter, div)
        if not built:
            return []
        events, _ = built
        if not any(e.pitch for e in events):
            return []
        bar = ET.Element(
            "measure", number=str(len(part.findall("measure")) + len(planned) + 1)
        )
        starts = {}
        for j, e in enumerate(events):
            e.column = j
            starts[j] = e.old
        if not rewrite(bar, events, starts, div, True):
            return []
        if max(e.old + e.length for e in events) < meter:
            bar.set("implicit", "yes")
        planned.append((bar, row))
        last_top = top
    for bar, row in planned:
        evidence.rows[0, len(part.findall("measure")), 1] = row
        part.append(bar)
    return [bar.get("number") for bar, _ in planned]


def recover_short_scan(part, evidence):
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw
    from pathlib import Path
    from tempfile import mkdtemp
    from zipfile import ZipFile
    from optical_input import staff_score, read_zipped

    last = max(r["number"] for r in evidence.rows.values())
    rows = [r for r in evidence.rows.values() if r["number"] == last]
    if any(r["staff"] != 1 or r["vector"] for r in rows):
        return []
    row = rows[-1]
    s = row["spacing"]
    bottom = max(
        max(line_y(r["lines"][-1], x) for x in (r["left"], r["right"])) for r in rows
    )
    start = round(bottom + 3.75 * s)
    ink = row["paths"].ink
    if ink.shape[0] - start < 5 * s:
        return []
    horizontal = cv2.morphologyEx(
        ink[start:], cv2.MORPH_OPEN, np.ones((1, max(3, round(6 * s))), np.uint8)
    )
    boxes = sorted(
        (int(y + start), int(x), int(x + w), int(h))
        for x, y, w, h, _ in cv2.connectedComponentsWithStats(horizontal)[2][1:]
        if 7 * s <= w <= 32 * s and h <= 0.3 * s
    )
    groups = []
    for i in range(len(boxes) - 4):
        five = boxes[i : i + 5]
        if (
            max(b[1] for b in five) - min(b[1] for b in five) < 0.4 * s
            and max(b[2] for b in five) - min(b[2] for b in five) < 0.4 * s
            and all(
                abs((b[0] - five[0][0]) - j * s) < 0.34 * s for j, b in enumerate(five)
            )
        ):
            groups.append(five)
    if len(groups) != 1:
        return []
    five = groups[0]
    a, b = min(q[1] for q in five), max(q[2] for q in five)
    # 原图中收尾小节线须贯穿五条谱线末端。_Require a closing barline across all five staff lines in the source.
    last_strip = ink[five[0][0] : five[-1][0] + 1, max(a, b - round(0.65 * s)) : b + 1]
    if not last_strip.size or last_strip.mean(axis=0).max() < 0.88:
        return []
    from subprocess import SubprocessError

    folder = Path(mkdtemp(prefix="short-staff-", dir=evidence.work))
    x0, y0 = max(0, a - round(6.5 * s)), max(0, five[0][0] - round(14 * s))
    height = five[-1][0] - y0 + round(14 * s)
    canvas = Image.new("L", (max(round(74 * s), b - x0 + round(32 * s)), height), 255)
    with Image.open(row["page"]) as original:
        canvas.paste(
            original.convert("L").crop(
                (
                    x0,
                    y0,
                    min(original.width, b + round(s)),
                    min(original.height, y0 + height),
                )
            ),
            (0, 0),
        )
    draw = ImageDraw.Draw(canvas)
    for y, _, _, h in five:
        draw.rectangle(
            (b - x0, y - y0, canvas.width - round(7 * s), y - y0 + h - 1), fill=0
        )
    crop = folder / "staff.png"
    canvas.save(crop)
    try:
        result = staff_score([crop], folder)
        book = next((folder / "audiveris").glob("*.omr"), None)
        if book is None:
            return []
        with ZipFile(book) as archive:
            sheet = ET.fromstring(read_zipped(archive, "sheet#1/sheet#1.xml"))
    except (OSError, ValueError, ET.ParseError, SubprocessError):
        return []
    stacks = sheet.findall("page/system/stack")
    candidates = [
        bar
        for bar in result.findall("part/measure")
        if bar.find("note/pitch") is not None
    ]
    if len(candidates) != 1 or not stacks:
        return []
    bar = candidates[0]
    if (
        result.find("part/measure") is not bar
        or abs(int(stacks[0].get("right")) - (b - x0)) > 0.65 * s
        or len(result.findall("part")) != 1
        or len(sheet.findall("page/system/part/staff")) != 1
    ):
        return []
    clef = bar.find("attributes/clef")
    if (
        clef is None
        or clef.findtext("sign") not in ("G", "F", "C")
        or not clef.findtext("line")
        or base((clef.findtext("sign"), int(clef.findtext("line")))) != row["base"]
        or bar.findtext("attributes/key/fifths") != str(row["key"])
        or bar.find("backup") is not None
    ):
        return []
    parts_bars = part.findall("measure")
    prior = next(
        (
            old.find("attributes/time")
            for old in reversed(parts_bars)
            if old.find("attributes/time") is not None
        ),
        None,
    )
    if prior is None or any(
        bar.findtext("attributes/time/" + k, prior.findtext(k)) != prior.findtext(k)
        for k in ("beats", "beat-type")
    ):
        return []
    div = int(bar.findtext("attributes/divisions", "1"))
    total = sum(
        Fraction(int(n.findtext("duration", "0")), div)
        for n in bar.findall("note")
        if n.find("chord") is None
    )
    beats, den = prior.findtext("beats", ""), prior.findtext("beat-type", "")
    if not beats.isdigit() or not den.isdigit() or not int(den):
        return []
    meter = Fraction(4 * int(beats), int(den))
    if not 0 < total <= meter:
        return []
    number = (
        str(int(parts_bars[-1].get("number")) + 1)
        if parts_bars[-1].get("number", "").isdigit()
        else str(len(parts_bars) + 1)
    )
    tail = ET.Element("measure", number=number)
    if total < meter:
        tail.set("implicit", "yes")
    attrs = ET.SubElement(tail, "attributes")
    ET.SubElement(attrs, "divisions").text = str(div)
    for n in bar:
        if n.tag not in {"attributes", "print"}:
            tail.append(n)
    part.append(tail)
    return [number]
