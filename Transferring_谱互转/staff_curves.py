"""把谱面延音线与前后相接的同音高音符配对。_Match printed ties to consecutive notes of the same sounding pitch."""

from collections import defaultdict
from fractions import Fraction
import xml.etree.ElementTree as ET


def set_tie(note, kind, enabled):
    for path, parent, tag in (
        ("tie", note, "tie"),
        ("notations/tied", note.find("notations"), "tied"),
    ):
        matches = [n for n in note.findall(path) if n.get("type") == kind]
        if not enabled:
            for n in matches:
                parent.remove(n)
        elif not matches:
            if parent is None:
                parent = ET.Element("notations")
                note.insert(
                    next(
                        (
                            i
                            for i, n in enumerate(note)
                            if n.tag in {"lyric", "play", "listen"}
                        ),
                        len(note),
                    ),
                    parent,
                )
            child = ET.Element(tag, type=kind)
            if tag == "tie":
                pos = next(
                    (
                        i
                        for i, n in enumerate(note)
                        if n.tag
                        in {
                            "instrument",
                            "voice",
                            "type",
                            "dot",
                            "accidental",
                            "stem",
                            "staff",
                            "beam",
                            "notations",
                            "lyric",
                        }
                    ),
                    len(note),
                )
            else:
                pos = next(
                    (i for i, n in enumerate(parent) if n.tag != "tied"), len(parent)
                )
            parent.insert(pos, child)


def printed_ties(root, evidence):
    from staff_evidence import HEADS, line_y, diatonic

    systems = defaultdict(list)
    for pi, part in enumerate(root.findall("part")):
        div = 1
        clock = Fraction()
        meter = Fraction(4)
        for mi, bar in enumerate(part.findall("measure")):
            div = int(bar.findtext("attributes/divisions", str(div)))
            a, b = (
                bar.findtext("attributes/time/beats"),
                bar.findtext("attributes/time/beat-type"),
            )
            if a and b and a.isdigit() and b.isdigit() and int(b):
                meter = Fraction(4 * int(a), int(b))
            cursor = on = end = Fraction()
            for n in bar:
                d = Fraction(int(n.findtext("duration", "0")), div)
                if n.tag in {"backup", "forward"}:
                    cursor += -d if n.tag == "backup" else d
                if n.tag != "note":
                    continue
                if n.find("chord") is None:
                    on = cursor
                    cursor += d
                end = max(end, cursor)
                pt = n.find("pitch")
                if pt is None or not d or n.get("default-x") is None:
                    continue
                si = int(n.findtext("staff", "1"))
                row = evidence.rows.get((pi, mi, si))
                if not row or not row["vector"]:
                    continue
                s = row["spacing"]
                val = diatonic(pt)
                position = row["left"] + float(n.get("default-x")) * row["units"] / 10
                hits = [
                    (abs(x - position), x, y)
                    for code, x, y in row["symbols"]
                    if code in HEADS
                    and abs(x - position) < 1.7 * s
                    and val
                    == row["base"] + round(2 * (line_y(row["lines"][4], x) - y) / s)
                ]
                if not hits:
                    continue
                _, x, y = min(hits)
                systems[id(row["system"]), pi, si].append(
                    (row, n, clock + on, d, x, y, (val, int(pt.findtext("alter", "0"))))
                )
            clock += end if bar.get("implicit") == "yes" else max(meter, end)
    changed = 0
    for records in systems.values():
        paths = records[0][0]["paths"]
        if not paths.tie_arcs:
            continue
        starts = defaultdict(list)
        for i, (_, n, on, d, x, y, pitch) in enumerate(records):
            starts[pitch, on].append(i)
        pairs = []
        edges = []
        for i, (row, n, on, d, x, y, pitch) in enumerate(records):
            s = row["spacing"]
            for j in starts.get((pitch, on + d), ()):
                _, m, _, _, xr, yr, _ = records[j]
                if xr < x + 0.5 * s:
                    continue
                key = len(pairs)
                pairs.append((n, m))
                for k, (ax, ay, bx, by, bend) in enumerate(paths.tie_arcs):
                    lx, ly, rx, ry = [v / s for v in (ax - x, ay - y, bx - xr, by - yr)]
                    if not (
                        -0.1 < lx < 2.85
                        and -1.3 < rx < 1.25
                        and abs(ly) < 1.2
                        and abs(ry) < 1.2
                        and abs(ly - ry) < 0.23
                        and abs(bend) > 0.18 * s
                    ):
                        continue
                    # 延音线从两个符头的同一侧弯出。_Ties curve to the same side of both noteheads.
                    # 和弦内声部的延音线可从符头旁起笔。_An inner chord tone's tie can start beside its head.
                    if bend * (ly + ry) < -0.55 * s:
                        continue
                    score = min(
                        abs(lx - 0.82) + abs(rx - 0.6),
                        abs(lx - 1.58) + abs(rx + 0.20),
                        abs(lx - 2.27) + abs(rx + 0.20),
                    )
                    score += 2 * abs(ly - ry) + 0.28 * abs(
                        abs(ly) - (0.8 if lx < 1.1 else 0.25)
                    )
                    edges.append((score, k, key))
        chosen = set()
        used = set()
        ambiguous = set()
        for cost, k, key in sorted(edges):
            if k in used or key in chosen:
                continue
            same = [
                v for v, c, kk in edges if c == k and kk != key and abs(v - cost) < 0.13
            ]
            if same:
                ambiguous.update(
                    kk for v, c, kk in edges if c == k and abs(v - cost) < 0.13
                )
                continue
            chosen.add(key)
            used.add(k)
        supported = {k for _, _, k in edges}
        for k, (n, m) in enumerate(pairs):
            before = (
                n.find("tie[@type='start']") is not None
                and m.find("tie[@type='stop']") is not None
            )
            if k in chosen:
                set_tie(n, "start", True)
                set_tie(m, "stop", True)
                changed += not before
            elif before and k not in supported and k not in ambiguous:
                # 只删同一行内两端齐全且原谱无对应弧线的延音线。_Drop only complete in-system ties with no printed arc.
                if sum(n is a for a, b in pairs) == sum(m is b for a, b in pairs) == 1:
                    set_tie(n, "start", False)
                    set_tie(m, "stop", False)
                    changed += 1
    return changed
