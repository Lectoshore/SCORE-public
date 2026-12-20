"""在同一谱行内将乐句弧线定位到发声的和弦音上。_Anchor phrase arcs to sounding chord tones in the same system."""

from collections import defaultdict
from fractions import Fraction as F
import xml.etree.ElementTree as ET


def reconcile_phrases(root, ev):
    from staff_evidence import HEADS, diatonic, line_y

    groups = defaultdict(list)
    for pi, p in enumerate(root.findall("part")):
        div = 1
        for mi, b in enumerate(p.findall("measure")):
            div = int(b.findtext("attributes/divisions", str(div)))
            clock = at = F()
            chord = None
            for n in b:
                dur = F(int(n.findtext("duration", "0")), div)
                if n.tag in ("backup", "forward"):
                    clock += dur * (1 if n.tag == "forward" else -1)
                if n.tag != "note":
                    continue
                is_chord = n.find("chord") is not None
                if not is_chord:
                    at = clock
                    clock += dur
                    chord = None
                pt = n.find("pitch")
                if pt is None or n.get("default-x") is None:
                    continue
                row = ev.rows.get((pi, mi, int(n.findtext("staff", "1"))))
                if not row or not row["vector"]:
                    continue
                s = row["spacing"]
                val = diatonic(pt)
                x = row["left"] + float(n.get("default-x")) * row["units"] / 10
                options = [
                    (abs(x - hx), hx, hy)
                    for c, hx, hy in row["symbols"]
                    if c in HEADS
                    and abs(hx - x) < 1.55 * s
                    and val
                    == row["base"] + round(2 * (line_y(row["lines"][4], hx) - hy) / s)
                ]
                if options:
                    _, x, y = min(options)
                else:
                    y = line_y(row["lines"][4], x) - (val - row["base"]) * s / 2
                if chord is None:
                    chord = {
                        "heads": [],
                        "nodes": [],
                        "row": row,
                        "part": pi,
                        "bar": mi,
                        "on": at,
                        "d": dur,
                    }
                    groups[id(row["system"])].append(chord)
                chord["heads"].append((x, y, val))
                chord["nodes"].append(n)
    for es in groups.values():
        for e in es:
            e["anchor"] = e["nodes"][
                min(range(len(e["heads"])), key=lambda j: e["heads"][j][2])
            ]
            for n in e["nodes"]:
                if n is e["anchor"]:
                    continue
                for slur in n.findall("notations/slur"):
                    nt = e["anchor"].find("notations")
                    if nt is None:
                        nt = ET.Element("notations")
                        anchor = e["anchor"]
                        anchor.insert(
                            next(
                                (
                                    i
                                    for i, c in enumerate(anchor)
                                    if c.tag in ("lyric", "play", "listen")
                                ),
                                len(anchor),
                            ),
                            nt,
                        )
                    n.find("notations").remove(slur)
                    nt.append(slur)
    return groups


def geometrical_pairs(groups):
    output = []
    for es in groups.values():
        chosen = set()
        paths = es[0]["row"]["paths"]
        if not paths or not paths.curves:
            continue
        if all(c in paths.tie_arcs for c in paths.curves):
            continue
        for curve in paths.curves:
            ax, ay, bx, by, bend = curve
            scores = [[], []]
            for e in es:
                s = e["row"]["spacing"]
                heads = e["heads"]
                xs = [x for x, y, v in heads]
                ys = [y for x, y, v in heads]
                for k, (x, y) in enumerate(((ax, ay), (bx, by))):
                    gap = (
                        (y - (max(ys) if bend > 0 else min(ys)))
                        * (1 if bend > 0 else -1)
                        / s
                    )
                    dx = min(abs((x - u) / s - 0.59) for u in xs)
                    if dx > 2.25 or not -0.62 < gap < 6.1:
                        continue
                    cost = 1.4 * dx + 0.35 * abs(gap - 1.12) + 1.4 * max(0, -gap)
                    scores[k].append((cost, e))
            if not all(scores):
                continue
            if curve in paths.tie_arcs:
                # 延音线连接相邻的同音高音符。_Ties join successive notes of the same pitch.
                # 跳过和弦内部或旁边的这类弧线。_Skip such arcs inside or alongside a chord.
                if any(
                    e["part"] == f["part"]
                    and any(
                        abs(ay - y1) < 1.25 * e["row"]["spacing"]
                        and abs(by - y2) < 1.25 * f["row"]["spacing"]
                        and v1 == v2
                        for x1, y1, v1 in e["heads"]
                        for x2, y2, v2 in f["heads"]
                    )
                    for c, e in scores[0]
                    for d, f in scores[1]
                    if e is not f
                ):
                    continue
            matches = sorted(
                (
                    (a + b, e, f)
                    for a, e in scores[0]
                    for b, f in scores[1]
                    if e["part"] == f["part"]
                    and (e["bar"], e["on"], e["d"] > 0)
                    < (f["bar"], f["on"], f["d"] > 0)
                ),
                key=lambda t: t[0],
            )
            if not matches:
                continue
            cost, e, f = matches[0]
            if cost > 5 or len(matches) > 1 and matches[1][0] - cost < 0.22:
                continue
            key = (id(e), id(f))
            if key in chosen:
                continue
            chosen.add(key)
            output.append((e, f))
    return output


def connect(groups, plans):
    original = []
    for es in groups.values():
        for e in es:
            n = e["anchor"]
            for sl in n.findall("notations/slur"):
                original.append(
                    (
                        e["part"],
                        e["bar"],
                        e["on"],
                        0 if sl.get("type") == "stop" else 1,
                        e,
                        sl,
                    )
                )
    opened = {}
    pairs = []
    for pi, bar, on, start, e, mark in sorted(original, key=lambda ev: ev[:4]):
        key = pi, mark.get("number", "1")
        if start:
            opened[key] = (e, mark)
        elif key in opened:
            a, first = opened.pop(key)
            pairs.append((a, e, first, mark))

    def pos(e):
        return (e["bar"], e["on"], e["d"] > 0)

    changes = 0
    for e, f in plans:
        if any(a is e and b is f for a, b, _, _ in pairs):
            continue
        if any(a is e or b is f for a, b, _, _ in pairs):
            continue
        occupied = {
            int(am.get("number", "1"))
            for a, b, am, bm in pairs
            if a["part"] == e["part"] and pos(a) < pos(f) and pos(e) < pos(b)
        }
        free = next((i for i in range(1, 17) if i not in occupied), None)
        if free is None:
            continue
        marks = []
        for g, kind in ((e, "start"), (f, "stop")):
            n = g["anchor"]
            nt = n.find("notations")
            if nt is None:
                nt = ET.Element("notations")
                n.insert(
                    next(
                        (
                            i
                            for i, c in enumerate(n)
                            if c.tag in ("lyric", "play", "listen")
                        ),
                        len(n),
                    ),
                    nt,
                )
            marks.append(ET.SubElement(nt, "slur", type=kind, number=str(free)))
        pairs.append((e, f, *marks))
        changes += 1
    return changes


def printed_phrases(root, evidence):
    groups = reconcile_phrases(root, evidence)
    return connect(groups, geometrical_pairs(groups))
