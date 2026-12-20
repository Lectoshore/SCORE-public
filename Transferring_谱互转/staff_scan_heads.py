"""从原图补回被遮挡的和弦符头和带斜线的短倚音。_Recover obscured chord heads and slashed grace notes from pixels."""

import cv2
import numpy as np

from staff_raster import HEAD


def chord_heads(system, paths, symbols, spacing, patterns):
    from staff_evidence import line_y

    s = spacing
    if s < 9:
        return []
    ink = paths.ink
    anchors = [(x, y) for c, x, y in symbols if c in HEAD]
    left, right = round(0.13 * s), round(1.36 * s)
    above, below = round(0.58 * s), round(0.59 * s)

    def crop(x, y):
        return ink[y - above : y + below + 1, x - left : x + right + 1]

    for c, x, y in symbols:
        if c != 0xE0A3 or len(patterns) >= 18 or paths.head_shape(c, x, y, s) != c:
            continue
        patch = crop(x, y)
        if patch.shape != (above + below + 1, left + right + 1):
            continue
        if not any(
            a.shape == patch.shape and np.mean(a != patch) < 0.065 for a in patterns
        ):
            patterns.append(patch.copy())
    scale_patterns = [
        a for a in patterns if a.shape == (above + below + 1, left + right + 1)
    ]
    if not scale_patterns:
        return []
    result = []
    staffs = [
        a.findall("lines/line")
        for a in system.findall("part/staff")
        if len(a.findall("lines/line")) == 5
    ]
    for x, y0 in anchors:
        for lines in staffs:
            if abs(line_y(lines[2], x) - y0) > 5.7 * s:
                continue
            bottom = line_y(lines[4], x)
            level = round(2 * (bottom - y0) / s)
            for step in range(level - 7, level + 8):
                y = round(bottom - step * s / 2)
                if not -9 <= step <= 18 or any(
                    abs(a - x) < 0.55 * s and abs(b - y) < 0.36 * s
                    for a, b in anchors + result
                ):
                    continue
                if paths.head_shape(0xE0A4, x, y, s) != 0xE0A3:
                    continue
                if not paths.stem(x, y, s):
                    continue
                margin = max(1, round(s * 0.13))
                roi = ink[
                    y - above - margin : y + below + margin + 1,
                    x - left - margin : x + right + margin + 1,
                ]
                if roi.shape != (
                    above + below + 1 + 2 * margin,
                    left + right + 1 + 2 * margin,
                ):
                    continue
                best = (0, 0, 0)
                for sample in scale_patterns:
                    _, score, _, (dx, dy) = cv2.minMaxLoc(
                        cv2.matchTemplate(roi, sample, cv2.TM_CCOEFF_NORMED)
                    )
                    if score > best[0]:
                        best = (score, dx, dy)
                if best[0] > 0.85:
                    result.append((x + best[1] - margin, y + best[2] - margin))
    return [(0xE0A3, x, y) for x, y in result]


def slashed_graces(system, paths, symbols, spacing):
    """在正常大小的主音符旁寻找带斜划线的短符干。_Look for a short stem with a diagonal slash beside a full-size note."""
    from staff_evidence import line_y
    from staff_raster import glyph

    s = spacing
    ink = paths.ink
    if s < 10:
        return []
    heads = [(x, y) for c, x, y in symbols if c in HEAD]
    found = []
    stems = {
        stem
        for x, y in heads
        for k in range(int(x - 3.5 * s) // 16, int(x - 0.1 * s) // 16 + 1)
        for stem in paths.stems.get(k, ())
        if 1.95 * s < stem[2] - stem[1] < 3.7 * s
    }
    staffs = [
        a.findall("lines/line")
        for a in system.findall("part/staff")
        if len(a.findall("lines/line")) == 5
    ]
    for cx, top, bottom in stems:
        for up in (True, False):
            tip, end = (top, bottom) if up else (bottom, top)
            x = round(cx - (0.85 if up else 0.04) * s)
            if not any(
                0.9 * s < hx - x < 3.3 * s and abs(hy - end) < 3.2 * s
                for hx, hy in heads
            ):
                continue
            middle = min(
                staffs, key=lambda lines: abs(line_y(lines[2], x) - end), default=None
            )
            if middle is None:
                continue
            base = line_y(middle[4], x)
            y = round(base - round((base - end) * 2 / s) * s / 2)
            if (
                abs(end - y) > 0.39 * s
                or x < s
                or y < 4 * s
                or x + 2 * s >= ink.shape[1]
                or y + 4 * s >= ink.shape[0]
            ):
                continue
            if any(
                abs(a - x) < 0.58 * s and abs(b - y) < 0.36 * s
                for a, b in heads + [(a, b) for c, a, b in found if c in HEAD]
            ):
                continue
            left, hi = round(cx - 0.95 * s), round(top + 0.12 * s)
            roi = ink[hi : round(bottom - 0.15 * s), left : round(cx + 1.04 * s)]
            strokes = cv2.HoughLinesP(
                roi,
                1,
                np.pi / 90,
                max(3, round(0.50 * s)),
                minLineLength=round(0.70 * s),
                maxLineGap=2,
            )
            if strokes is None:
                continue
            slash = False
            for ((a, b, c, d),) in strokes:
                if a > c:
                    a, c, b, d = c, a, d, b
                if (
                    not a + left < cx - 0.15 * s < cx + 0.15 * s < c + left
                    or not 0.38 < (b - d) / max(1, c - a) < 1.65
                ):
                    continue
                cross = hi + b + (d - b) * (cx - left - a) / (c - a)
                if (
                    0.23 * s < (cross - tip) * (1 if up else -1) < 1.75 * s
                    and abs(cross - y) > 0.65 * s
                ):
                    slash = True
                    break
            if not slash:
                continue
            best = (0, x, y)
            for face in ("Leland", "Bravura"):
                for scale in (0.70, 0.77):
                    template, dx, dy = glyph(0xE0A4, round(4 * s * scale), face)
                    margin = round(0.22 * s)
                    x0, y0 = x - dx - margin, y - dy - margin
                    patch = ink[
                        y0 : y0 + template.shape[0] + 2 * margin + 1,
                        x0 : x0 + template.shape[1] + 2 * margin + 1,
                    ]
                    if any(a < b for a, b in zip(patch.shape, template.shape)):
                        continue
                    _, confidence, _, (xx, yy) = cv2.minMaxLoc(
                        cv2.matchTemplate(patch, template, cv2.TM_CCOEFF_NORMED)
                    )
                    if confidence > best[0]:
                        best = (confidence, x0 + xx + dx, y0 + yy + dy)
            if best[0] < 0.72:
                continue
            _, gx, gy = best
            gx, gy = int(gx), int(gy)
            if abs(gy - y) > 0.25 * s:
                continue
            paths.widths[gx, gy] = 0.96 * s
            paths.detected[gx, gy] = (cx, tip, "up" if up else "down", 1)
            paths.grace_stems.add((round(cx), round(tip)))
            found.extend(
                [(0xE0A4, gx, gy), (0xE240 if up else 0xE241, round(cx), round(tip))]
            )
    return found
