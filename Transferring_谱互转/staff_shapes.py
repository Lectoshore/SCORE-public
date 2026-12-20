"""从矢量路径读取直符干、四边形符杠和三连音数字。_Read stems, beam quadrilaterals and triplet digits from vector paths."""

from collections import defaultdict
from fractions import Fraction as F
import re
import xml.etree.ElementTree as ET

NUM = r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?"


class PageLines:
    def __init__(self, path, size):
        self.stems = defaultdict(list)
        self.beams = defaultdict(list)
        self.slashes = defaultdict(list)
        self.curves = []
        self.tie_arcs = []
        self.horizontals = []
        if not path.is_file():
            return
        r = ET.parse(path).getroot()
        _, _, w, h = map(float, r.get("viewBox").split())
        sx, sy = size[0] / w, size[1] / h
        body = r.find("{*}g")
        if body is None:
            return
        for p in body.findall(".//{*}path"):
            d = p.get("d", "")
            if not d:
                continue
            subpaths = re.findall(r"M\s*[^M]+", d)
            transform = p.get("transform", "")
            if transform and not transform.startswith("matrix("):
                continue
            a, b, c, dy, tx, ty = (
                map(float, re.findall(NUM, transform))
                if transform
                else (1, 0, 0, 1, 0, 0)
            )
            style = p.get("style", "")
            if (
                re.match(r"^M[^A-Za-z]+C[^A-Za-z]+C[^A-Za-z]+Z", d)
                and "fill:none" not in style
            ):
                vals = list(map(float, re.findall(NUM, d)))
                pts = [
                    ((a * x + c * y + tx) * sx, (b * x + dy * y + ty) * sy)
                    for x, y in zip(vals[::2], vals[1::2])
                ]
                if len(pts) >= 7:
                    (x1, y1), (u, v), (w, z), (x2, y2) = pts[:4]
                    if x2 > x1 + 3:
                        curve = (x1, y1, x2, y2, (v + z - y1 - y2) / 2)
                        self.curves.append(curve)
                        if (
                            abs((u - x1) / (x2 - x1) - 0.2) < 0.008
                            and abs((x2 - w) / (x2 - x1) - 0.2) < 0.008
                        ):
                            self.tie_arcs.append(curve)
            if re.search(r"[CcQqAaSsTtHhVv]", d):
                continue
            for sub in subpaths:
                xy = [
                    (float(x), float(y))
                    for x, y in re.findall(
                        r"(?:" + r"[ML]\s*)(" + NUM + r")\s*[, ]\s*(" + NUM + r")", sub
                    )
                ]
                pts = [
                    ((a * x + c * y + tx) * sx, (b * x + dy * y + ty) * sy)
                    for x, y in xy
                ]
                if len(pts) == 2 and "fill:none" in style:
                    (x1, y1), (x2, y2) = pts
                    if abs(x1 - x2) < 1.3 and abs(y2 - y1) > 9:
                        x = (x1 + x2) / 2
                        self.stems[int(x) // 16].append((x, min(y1, y2), max(y1, y2)))
                    elif abs(x1 - x2) > 3 and abs(y1 - y2) > 2:
                        for k in range(
                            int(min(x1, x2)) // 16, int(max(x1, x2)) // 16 + 1
                        ):
                            self.slashes[k].append((x1, y1, x2, y2))
                    elif abs(y1 - y2) < 1.3 and abs(x2 - x1) > 30:
                        self.horizontals.append(
                            (min(x1, x2), max(x1, x2), (y1 + y2) / 2)
                        )
                elif len(pts) in (4, 5) and "fill:none" not in style:
                    rows = sorted(pts[:4])
                    (x1, y1), (lx, ly), (rx, ry), (x2, y2) = rows
                    if abs(lx - x1) > 2 or abs(rx - x2) > 2 or x2 - x1 < 4:
                        continue
                    lo, hi = sorted((y1, ly))
                    lo2, hi2 = sorted((ry, y2))
                    if not 1 < hi - lo < 35 or abs((hi - lo) - (hi2 - lo2)) > 2.5:
                        continue
                    beam = (x1, x2, lo, lo2, hi - lo)
                    for k in range(int(x1) // 16 - 1, int(x2) // 16 + 2):
                        self.beams[k].append(beam)

    def stem(self, x, y, s):
        candidates = []
        for k in range(int(x - 0.35 * s) // 16, int(x + 1.8 * s) // 16 + 1):
            for cx, top, bottom in self.stems.get(k, ()):
                if (
                    top > y + 0.45 * s
                    or bottom < y - 0.45 * s
                    or bottom - top < 1.8 * s
                    or bottom - top > 17 * s
                ):
                    continue
                direction = "up" if cx > x + 0.55 * s else "down"
                dx = abs(cx - x - (1.15 * s if direction == "up" else 0.07 * s))
                if dx > 0.48 * s:
                    continue
                tip = top if direction == "up" else bottom
                if (y - tip if direction == "up" else tip - y) < 1.2 * s:
                    continue
                candidates.append((dx, cx, tip, direction))
        if not candidates:
            return None
        _, cx, tip, way = min(candidates)
        beams = []
        for x1, x2, a, b, thick in self.beams.get(int(cx) // 16, ()):
            if (
                not x1 - 0.18 * s <= cx <= x2 + 0.18 * s
                or not 0.22 * s < thick < 0.93 * s
            ):
                continue
            yy = a + (b - a) * (cx - x1) / (x2 - x1) + thick / 2
            if abs(yy - tip) < 3 * s and not any(abs(q - yy) < 0.23 * s for q in beams):
                beams.append(yy)
        if not any(abs(yy - tip) < 0.78 * s for yy in beams):
            beams.clear()
        return cx, tip, way, len(beams)

    def slashed(self, cx, y, tip, spacing):
        for x1, y1, x2, y2 in self.slashes.get(int(cx) // 16, ()):
            if (
                min(x1, x2) < cx < max(x1, x2)
                and 0.55 * spacing < abs(x2 - x1) < 2.2 * spacing
            ):
                cross = y1 + (y2 - y1) * (cx - x1) / (x2 - x1)
                if min(tip, y) < cross < max(tip, y):
                    return True
        return False


def beamed_three(group, row):
    """要求一条完整符杠恰好连接这三根符干。_Require one complete beam joining exactly these three stems."""
    paths, spacing = row["paths"], row["spacing"]
    if (
        len({g["length"] for g in group}) != 1
        or group[0]["length"] > F(1, 2)
        or any(not g["heads"] or g["dotted"] for g in group)
    ):
        return False
    heads = [g["heads"][0] for g in group]
    if len({h["stem"] for h in heads}) != 1 or any(h["tip"] is None for h in heads):
        return False
    x1, x2 = heads[0]["cx"], heads[-1]["cx"]
    if x2 - x1 < 1.8 * spacing:
        return False
    if row["vector"]:
        beams = paths.beams.get(int(x1) // 16, ())
        if not any(
            abs(left - x1) < 0.4 * spacing
            and abs(right - x2) < 0.4 * spacing
            and abs(top - heads[0]["tip"]) < spacing
            and abs(end - heads[-1]["tip"]) < spacing
            for left, right, top, end, width in beams
        ):
            return False
    else:
        # 识别图中记录了从扫描图直接测得的符杠两端坐标。_The recognition graph gives beam endpoints measured on the scan.
        # 核对符杠与两端及中间符干的交点，排除更长的连杠组。_Check all three stem intersections to rule out longer groups.
        if "beamSegments" not in row:
            segments = []
            for beam in row["system"].findall("sig/inters/beam"):
                points = beam.findall("median/*")
                if len(points) == 2:
                    segments.append(
                        sorted((float(p.get("x")), float(p.get("y"))) for p in points)
                    )
            row["beamSegments"] = segments
        for (left, top), (right, end) in row["beamSegments"]:
            if (
                right > left
                and abs(left - x1) < 0.48 * spacing
                and abs(right - x2) < 0.48 * spacing
                and all(
                    abs(
                        top + (end - top) * (h["cx"] - left) / (right - left) - h["tip"]
                    )
                    < 0.95 * spacing
                    for h in heads
                )
            ):
                return True
        # 沿两外侧符干间的主符杠采样，检查两端留白。_Sample the main beam between stems and check both end gaps.
        samples = []
        for k in range(-1, 22):
            ratio = k / 20
            x = round(x1 + (x2 - x1) * ratio)
            y = round(heads[0]["tip"] + (heads[-1]["tip"] - heads[0]["tip"]) * ratio)
            pad = max(1, round(0.32 * spacing))
            if (
                x < 0
                or x >= paths.ink.shape[1]
                or y - pad < 0
                or y + pad >= paths.ink.shape[0]
            ):
                return False
            samples.append(bool(paths.ink[y - pad : y + pad + 1, x].any()))
        if sum(samples[1:-1]) < 20 or samples[0] and samples[-1]:
            return False
    return True


def fit_triplets(lane, row, meter):
    """根据数字或符杠为三连音分组。_Group triplets by printed numerals or beams.
    要求只有一种分组能解释多余的时值。_Require a unique grouping that accounts for the excess duration.
    """
    from functools import lru_cache

    excess = sum(g["length"] for g in lane) - meter
    if excess <= 0 or len(lane) > 96:
        return False
    spacing = row["spacing"]
    symbols = row["symbols"] if row["vector"] else row["nearby_tuplets"]
    digits = [(x, y) for c, x, y in symbols if c in (51, 0xE883)]
    options = defaultdict(list)
    marked = set()
    for start in range(len(lane) - 1):
        for count in (2, 3):
            group = lane[start : start + count]
            if len(group) != count or any(
                g.get("tuple") is not None or g["dotted"] for g in group
            ):
                continue
            lengths = [g["base"] for g in group]
            if (
                count == 3
                and max(lengths) != min(lengths)
                or count == 2
                and max(lengths) != 2 * min(lengths)
            ):
                continue
            left, right = group[0]["x"], group[-1]["x"]
            if right - left < 1.5 * spacing:
                continue
            center = (left + right) / 2
            distances = [
                abs(x - center) / spacing
                for x, y in digits
                if abs(x - center) < max(1.85 * spacing, (right - left) * 0.21)
                and (
                    row["vector"]
                    or any(
                        abs(head["y"] - y) < 6 * spacing
                        for g in group
                        for head in g["heads"]
                    )
                )
            ]
            if row["vector"] and not distances:
                # 钢琴双谱表之间的连音括号可能更靠近对侧谱表。_Piano tuplet brackets can sit nearer the opposite staff.
                distances = [
                    abs(x - center) / spacing
                    for _, x, y in row["nearby_tuplets"]
                    if abs(x - center) < 1.6 * spacing
                    and any(
                        abs(y - head["y"]) < 3.5 * spacing
                        for g in group
                        for head in g["heads"]
                    )
                ]
            if distances:
                cost = round(min(distances), 2)
                marked.add((start, count))
            elif count == 3 and beamed_three(group, row):
                cost = 2.5
            else:
                continue
            reduction = sum(lengths) / 3
            if reduction <= excess:
                options[start].append((count, reduction, cost))

    @lru_cache(None)
    def arrangements(start, remaining):
        if not remaining:
            return [(0.0, ())]
        if start >= len(lane):
            return []
        choices = list(arrangements(start + 1, remaining))
        for count, reduction, cost in options.get(start, ()):
            if reduction <= remaining:
                choices.extend(
                    (score + cost, ((start, count),) + groups)
                    for score, groups in arrangements(
                        start + count, remaining - reduction
                    )
                )
        return sorted(choices)[:2]

    plans = arrangements(0, excess)
    if not plans or len(plans) > 1 and plans[1][0] - plans[0][0] < 0.36:
        return False
    for start, count in plans[0][1]:
        group = lane[start : start + count]
        joined = count == 3 and beamed_three(group, row)
        for i, g in enumerate(group):
            g["length"] *= F(2, 3)
            g["tuple"] = 0 if i == 0 else 2 if i == count - 1 else 1
            if joined:
                g["primaryBeam"] = ("begin", "continue", "end")[i]
                g["hideTupletNumber"] = (start, count) not in marked
    return True


def physical_lane(row, events, meter):
    """还原一行谱表的完整单声部节奏线。_Recover one complete rhythmic line on a staff.
    同时发声的和弦音算作一个起音。_Count simultaneous chord tones as one onset.
    """
    if row.get("paths") is None or any(
        n.find("grace") is not None for e in events for n in e.notes
    ):
        return None
    from staff_evidence import HEADS, line_y, pitch_at

    symbols = row["symbols"]
    s = row["spacing"]
    left = row["left"]
    paths = row["paths"]
    heads = []
    for code, x, y in symbols:
        if code not in HEADS:
            continue
        value = pitch_at(row, x, y)
        trace = paths.stem(x, y, s) if code != 0xE0A2 else None
        if trace:
            cx, tip, stem, nbeams = trace
            flags = [
                (c - 0xE240) // 2 + 1
                for c, fx, fy in row["flags"]
                if (c - 0xE240) % 2 == (stem == "down")
                and abs(cx - fx) < 0.5 * s
                and abs(tip - fy) < 1.9 * s
            ]
        else:
            cx, stem, nbeams, flags = x, "", 0, []
        length = (
            F(4 if code == 0xE0A2 else 2)
            if code != 0xE0A4
            else F(1, 2 ** max([nbeams, *flags]))
        )
        dots = sorted(
            dx
            for c, dx, dy in symbols
            if c == 0xE1E7 and 0.9 * s < dx - x < 2.6 * s and abs(dy - y) < 0.7 * s
        )
        width = row["widths"].get((x, y))
        small = width and width < (0.81 if row["vector"] else 0.88) * row.get(
            "normalWidths", {}
        ).get(code, 0)
        grace = bool(small and trace and flags)
        heads.append(
            dict(
                x=x,
                y=y,
                value=value,
                cx=cx,
                stem=stem,
                length=length,
                dotted=bool(dots),
                code=code,
                grace=grace,
                slash=bool(grace and paths.slashed(cx, y, tip, s)),
                traced=bool(trace),
                tip=tip if trace else None,
            )
        )
    if not heads:
        return None
    heads.sort(key=lambda h: h["x"])
    # 二度音的符头分列共用符干两侧，常遮住连接处。_Heads a second apart straddle one stem and can hide the join.
    for h in heads:
        if h["code"] != 0xE0A4 or h["grace"]:
            continue
        neighbours = [
            other
            for other in heads
            if other is not h
            and other["traced"]
            and not other["grace"]
            and other["code"] == h["code"]
            and abs(h["value"] - other["value"]) <= 1
            and 0.85 * s < abs(h["x"] - other["x"]) < 1.42 * s
        ]
        neighbours = [
            n
            for n in neighbours
            if not h["traced"]
            or abs(h["cx"] - n["cx"]) < 0.16 * s
            and (
                h["length"] == n["length"]
                or h["stem"] != n["stem"]
                and n["length"] < h["length"]
                and (
                    abs(n["tip"] - n["y"]) > abs(h["tip"] - h["y"]) + 0.6 * s
                    or any(
                        other["traced"]
                        and abs(other["cx"] - n["cx"]) < 0.16 * s
                        and abs(other["y"] - h["tip"]) < 0.48 * s
                        for other in heads
                    )
                )
            )
        ]
        if neighbours:
            mate = min(
                neighbours, key=lambda other: abs(other["cx"] - h["x"] - 0.5 * s)
            )
            for field in ("cx", "stem", "length", "tip"):
                h[field] = mate[field]
            h["traced"] = True
        if not h["traced"]:
            return None
    columns = []
    for h in heads:
        shared = None
        for col in reversed(columns[-4:]):
            old = col[0]
            if (
                old["length"] != h["length"]
                or old["stem"] != h["stem"]
                or old["grace"] != h["grace"]
                or old["tip"] is not None
                and h["tip"] is not None
                and abs(old["tip"] - h["tip"]) > 0.75 * s
                and (row["vector"] or old["dotted"] != h["dotted"])
            ):
                continue
            if (
                abs(old["x"] - h["x"]) < 0.26 * s
                or h["stem"]
                and abs(h["cx"] - old["cx"]) < 0.16 * s
                and abs(h["x"] - old["x"]) < 1.6 * s
            ):
                shared = col
                break
        if shared is not None:
            shared.append(h)
        else:
            columns.append([h])
    music = []
    for col in columns:
        base = col[0]["length"]
        dotted = any(h["dotted"] for h in col)
        grace = col[0]["grace"]
        music.append(
            dict(
                x=min(h["x"] for h in col),
                heads=col,
                base=base,
                length=F() if grace else base * (F(3, 2) if dotted else 1),
                dotted=dotted,
                stem=col[0]["stem"],
                grace=grace,
                slash=col[0]["slash"],
            )
        )
    for c, x, y in symbols:
        if not 0xE4E3 <= c <= 0xE4EB:
            continue
        base = meter if c == 0xE4E3 else F(2, 2 ** (c - 0xE4E4))
        dotted = any(
            z == 0xE1E7 and 0.4 * s < dx - x < 2.5 * s and abs(dy - y) < 0.85 * s
            for z, dx, dy in symbols
        )
        middle = line_y(row["lines"][2], x)
        rest_lane = (
            "up" if y < middle - 0.4 * s else "down" if y > middle + 0.4 * s else ""
        )
        music.append(
            dict(
                x=x,
                heads=[],
                base=base,
                length=base * (F(3, 2) if dotted else 1),
                dotted=dotted,
                stem=rest_lane,
            )
        )
    if not row["vector"]:
        for e in events:
            if e.pitch:
                continue
            rest = e.notes[0]
            dotted = rest.find("dot") is not None
            base = e.length / (F(3, 2) if dotted else 1)
            if (
                rest.findtext("time-modification/actual-notes") == "3"
                and rest.findtext("time-modification/normal-notes") == "2"
            ):
                base = {"quarter": F(1), "eighth": F(1, 2), "16th": F(1, 4)}.get(
                    rest.findtext("type"), base
                )
            music.append(
                dict(
                    x=left + e.x * row["units"] / 10,
                    heads=[],
                    base=base,
                    length=base * (F(3, 2) if dotted else 1),
                    dotted=dotted,
                    stem=e.stem,
                )
            )
    music.sort(key=lambda g: g["x"])
    grace = [g for g in music if g.get("grace")]
    music = [g for g in music if not g.get("grace")]
    if not music:
        return None
    for g in grace:
        neighbours = [
            m for m in music if m["heads"] and 0.65 * s < m["x"] - g["x"] < 3.35 * s
        ]
        if not neighbours:
            return None
        first_x = neighbours[0]["x"]
        g["following"] = min(
            (m for m in neighbours if m["x"] - first_x < 0.35 * s),
            key=lambda m: min(
                abs(a["value"] - b["value"]) for a in g["heads"] for b in m["heads"]
            ),
        )

    def include_grace():
        for g in grace:
            g["on"] = g["following"]["on"]
            g["voice"] = g["following"].get("voice", 1)
        return sorted(music + grace, key=lambda g: g["x"])

    def full(lane):
        if not lane:
            return False
        total = sum(g["length"] for g in lane)
        if total != meter and not fit_triplets(lane, row, meter):
            return False
        t = F()
        for g in lane:
            g["on"] = t
            t += g["length"]
        return True

    collision = any(b["x"] - a["x"] < 0.85 * s for a, b in zip(music, music[1:]))
    if not collision and full(music):
        return include_grace()
    if (
        not collision
        and row.get("printedPartial")
        and sum(g["length"] for g in music) < meter
    ):
        t = F()
        for g in music:
            g["on"] = t
            t += g["length"]
        return include_grace()
    # 持续音与行进中的和弦可能横向对齐，甚至符干同向。_A held note and a moving chord can share x and stem direction.
    # 结合持续声部、小节时值和首拍对齐情况区分声部。_Check the held line, bar length and downbeat to separate voices.
    held = [
        g
        for g in music
        if min(meter, max(2, meter / 2)) <= g["length"] <= meter and g["heads"]
    ]
    if any(g["length"] == meter for g in held):
        held = [g for g in held if g["length"] == meter]
    if len(held) == 1:
        extra = held[0]
        other = [g for g in music if g is not extra]
        together = next(
            (g for g in other if g["heads"] and abs(g["x"] - extra["x"]) < 1.4 * s),
            None,
        )
        complete = False
        if together and all(
            b["x"] - a["x"] > 0.75 * s for a, b in zip(other, other[1:])
        ):
            complete = full(other)
            if (
                not complete
                and extra["length"] == meter
                and together is other[0]
                and sum(g["length"] for g in other) < meter
            ):
                t = F()
                for g in other:
                    g["on"] = t
                    t += g["length"]
                complete = True
        if (
            not complete
            and together
            and extra["length"] == meter
            and together is next(g for g in other if g["heads"])
        ):
            by_x = []
            for g in other:
                if not by_x or g["x"] - by_x[-1][0]["x"] > 0.46 * s:
                    by_x.append([])
                by_x[-1].append(g)
            chords = [[g for g in col if g["heads"]] for col in by_x]
            if (
                all(
                    chord and len({g["length"] for g in chord}) == 1 for chord in chords
                )
                and sum(chord[0]["length"] for chord in chords) == meter
            ):
                extra["on"] = F()
                extra["voice"] = (
                    2
                    if extra["heads"][0]["value"] < together["heads"][0]["value"]
                    else 1
                )
                t = F()
                ends = {}
                for col, chord in zip(by_x, chords):
                    notes = sorted(
                        chord, key=lambda g: -max(h["value"] for h in g["heads"])
                    )
                    for i, g in enumerate(notes):
                        g["on"], g["voice"] = (
                            t,
                            (3 - extra["voice"] if i == 0 else i + 2),
                        )
                        ends[g["voice"]] = t + g["length"]
                    for rest in (g for g in col if not g["heads"]):
                        lane = next(
                            i for i in range(3, 3 + len(other)) if ends.get(i, 0) <= t
                        )
                        rest["on"], rest["voice"] = t, lane
                        ends[lane] = t + rest["length"]
                    t += chord[0]["length"]
                if max(ends.values()) <= meter:
                    return include_grace()
        if complete and together["on"] + extra["length"] <= meter:
            extra["on"] = together["on"]
            extra["voice"] = (
                2 if extra["heads"][0]["value"] < together["heads"][0]["value"] else 1
            )
            for g in other:
                g["voice"] = 3 - extra["voice"]
            return include_grace()

    def polyphony():
        return (
            include_grace()
            if row["vector"]
            and polyphonic_columns(music, events, meter, left, s, row["units"])
            else None
        )

    if any(not g["stem"] for g in music):
        return polyphony()
    upper = [g for g in music if g["stem"] == "up"]
    lower = [g for g in music if g["stem"] == "down"]
    if not upper or not lower:
        return polyphony()
    if any(
        b["x"] - a["x"] < 0.6 * s
        for lane in (upper, lower)
        for a, b in zip(lane, lane[1:])
    ):
        return polyphony()
    done = [full(lane) for lane in (upper, lower)]
    if not any(done):
        return polyphony()
    if all(done):
        # 行进声部可能提前结束，由另一声部奏出最后一拍。_One voice may end early while the other plays the last beat.
        # 要求音符间距均匀，且符杠每三根符干独立成组。_Require even spacing and separate beams spanning three stems each.
        # 另一声部须在最后一组结束时起音。_The other voice must have an onset at the end of the final group.
        for lane, other in ((upper, lower), (lower, upper)):
            if (
                len(lane) < 6
                or len(lane) % 3
                or any(g["length"] != F(1, 2) for g in lane)
            ):
                continue
            gaps = [b["x"] - a["x"] for a, b in zip(lane, lane[1:])]
            step = sum(gaps) / len(gaps)
            boundary = F(len(lane), 3)
            if (
                min(gaps) < 0.87 * step
                or max(gaps) > 1.13 * step
                or abs(other[0]["x"] - lane[0]["x"]) > 1.95 * s
                or not any(
                    g["on"] == boundary
                    and abs(g["x"] - lane[-1]["x"] - step) < 0.50 * s
                    for g in other
                )
                or not all(
                    beamed_three(lane[i : i + 3], row) for i in range(0, len(lane), 3)
                )
            ):
                continue
            for i, g in enumerate(lane):
                g.update(
                    length=F(1, 3),
                    on=F(i, 3),
                    tuple=i % 3,
                    primaryBeam=("begin", "continue", "end")[i % 3],
                )
    for lane, ok, other in ((upper, done[0], lower), (lower, done[1], upper)):
        if ok:
            continue
        length = sum(g["length"] for g in lane)
        if length > meter:
            return polyphony()
        t = F()
        if abs(lane[0]["x"] - other[0]["x"]) > 1.45 * s:
            # 一个声部延续时，另一声部可省略进入前的休止符。_A later voice may enter over another with no printed rest.
            offsets = set()
            for g in lane:
                for anchor in other:
                    if abs(g["x"] - anchor["x"]) < 0.46 * s:
                        offsets.add(anchor["on"] - t)
                t += g["length"]
            if len(offsets) != 1:
                return polyphony()
            t = offsets.pop()
            if (
                t < 0
                or t + length > meter
                or not any(
                    abs(lane[0]["x"] - g["x"]) < 1.95 * s and g["on"] == t
                    for g in other
                )
            ):
                return polyphony()
        for g in lane:
            g["on"] = t
            t += g["length"]
    for g in upper:
        g["voice"] = 1
    for g in lower:
        g["voice"] = 2
    return include_grace()


def polyphonic_columns(music, events, meter, left, spacing, units):
    """将同一横向位置的符干分给至多四个声部。_Schedule stems at each horizontal position across up to four voices."""
    from itertools import permutations

    if not 3 <= len(music) <= 65:
        return False
    columns = []
    for g in sorted(music, key=lambda m: m["x"]):
        if not columns or g["x"] - columns[-1][0]["x"] > 0.46 * spacing:
            columns.append([])
        columns[-1].append(g)
    width = max(map(len, columns))
    if not 2 <= width <= 4:
        return False
    # 重算起音前，只采纳与当前音组匹配的初步识别结果。_Match OMR estimates to the same group before retiming it.
    priors = {}
    for g in music:
        candidates = [
            e
            for e in events
            if bool(g["heads"]) == e.pitch
            and abs(left + e.x * units / 10 - g["x"]) < 0.48 * spacing
            and (not e.stem or not g["stem"] or e.stem == g["stem"])
        ]
        priors[id(g)] = [e.old for e in candidates]
    for lanes in range(width, min(4, width + 1) + 1):
        clocks = (F(),) * lanes
        # 状态记录各声部的结束时点和末个符干方向。_Track each voice’s end time and last stem direction.
        # 同时保留前一列时点、代价和分配历史。_Also keep the previous column time, cost and assignment history.
        states = {(clocks, ("",) * lanes, F(-1)): (0, ())}
        for col in columns:
            next_states = {}
            for (ends, ways, last), (old_cost, history) in states.items():
                for t in sorted(set(ends)):
                    if t <= last or any(t + g["length"] > meter for g in col):
                        continue
                    available = [j for j, e in enumerate(ends) if e <= t]
                    if len(available) < len(col):
                        continue
                    for ids in permutations(available, len(col)):
                        stops = list(ends)
                        stems = list(ways)
                        cost = old_cost
                        for g, j in zip(col, ids):
                            if ends[j] != t:
                                cost += 0.8 if ends[j] == 0 else 3 + float(t - ends[j])
                            if ways[j] and g["stem"] and g["stem"] != ways[j]:
                                cost += 1.4
                            if not ways[j] and g["stem"]:
                                cost += 0.07 * abs(j - (g["stem"] == "down"))
                            if priors[id(g)]:
                                cost += 0.7 * min(
                                    1, float(min(abs(v - t) for v in priors[id(g)]))
                                )
                            stops[j] = t + g["length"]
                            if g["stem"]:
                                stems[j] = g["stem"]
                        k = (tuple(stops), tuple(stems), t)
                        if k not in next_states or next_states[k][0] > cost:
                            next_states[k] = (cost, history + ((t, ids),))
            if not next_states:
                break
            states = dict(sorted(next_states.items(), key=lambda item: item[1][0])[:80])
        else:
            finals = sorted(
                (v for (ends, ways, last), v in states.items() if max(ends) == meter),
                key=lambda v: v[0],
            )
            if not finals:
                continue
            cost, chosen = finals[0]
            if cost > max(3, len(music) * 0.42):
                continue
            best_times = [t for t, _ in chosen]
            if any(
                abs(k - cost) < 0.08 and [t for t, _ in hist] != best_times
                for k, hist in finals[1:]
            ):
                continue
            for col, (t, ids) in zip(columns, chosen):
                for g, j in zip(col, ids):
                    g["on"] = t
                    g["voice"] = j + 1
            return True
    return False
