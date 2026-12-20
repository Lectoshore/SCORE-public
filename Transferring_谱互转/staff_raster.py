"""按谱线间距在扫描图上复核符头、变音记号和八度标记。_Check heads, accidentals and octave marks at scan scale."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(1)
FONT = Path(__file__).parent / "tools/dolce/Bravura.otf"
HEAD = (0xE0A2, 0xE0A3, 0xE0A4)


@lru_cache(maxsize=1)
def leland_font():
    jar = (
        FONT.parents[3]
        / ".conda/tools/omr/audiveris-5.11.0/opt/audiveris/lib/app/audiveris.jar"
    )
    with ZipFile(jar) as archive:
        return archive.read("res/Leland.otf")


@lru_cache(maxsize=320)
def glyph(code, font_size, face="Bravura"):
    font = ImageFont.truetype(
        BytesIO(leland_font()) if face == "Leland" else str(FONT), font_size
    )
    x, y, r, b = font.getbbox(chr(code), anchor="ls")
    pad = max(2, font_size // 25)
    im = Image.new("L", (r - x + pad * 2, b - y + pad * 2))
    ImageDraw.Draw(im).text(
        (pad - x, pad - y), chr(code), font=font, anchor="ls", fill=255
    )
    return np.array(im), pad - x, pad - y


def tuplet_samples(pages, archive):
    """从高置信度的识别结果学习本谱三连音的数字字形。_Learn the triplet digit from reliable detections in this score."""
    import xml.etree.ElementTree as ET

    templates = []
    for number, page in enumerate(pages, 1):
        name = f"sheet#{number}/sheet#{number}.xml"
        if (
            name not in archive.namelist()
            or archive.getinfo(name).file_size > 64 * 1024**2
        ):
            continue
        root = ET.fromstring(archive.read(name))
        spacing = float(root.find("scale/interline").get("main"))
        with Image.open(page) as image:
            for mark in root.findall(".//sig/inters/tuplet[@shape='TUPLET_THREE']"):
                if float(mark.get("ctx-grade", mark.get("grade", "0"))) < 0.72:
                    continue
                box = mark.find("bounds")
                if box is None:
                    continue
                x, y, w, h = (int(box.get(k)) for k in ("x", "y", "w", "h"))
                if not (
                    0.4 * spacing < w < 1.7 * spacing
                    and 0.7 * spacing < h < 2.1 * spacing
                ):
                    continue
                pattern = 255 - np.array(
                    image.crop((x - 1, y - 1, x + w + 1, y + h + 1)).convert("L")
                )
                if any(
                    pattern.shape == old.shape
                    and np.mean(np.abs(pattern.astype(np.int16) - old)) < 24
                    for _, old in templates
                ):
                    continue
                templates.append((spacing, pattern))
                if len(templates) >= 6:
                    return templates
    return templates


def visual_symbols(page, system, spacing, octave_hints=(), native=(), numerals=()):
    with Image.open(page) as image:
        gray = 255 - np.array(image.convert("L"))
    height, width = gray.shape
    staffs = system.findall("part/staff")
    points = [
        (float(p.get("x")), float(p.get("y")))
        for staff in staffs
        for p in staff.findall("lines/line/point")
    ]
    if not points:
        return []
    x0 = max(0, int(min(x for x, y in points) - spacing))
    x1 = min(width, int(max(x for x, y in points) + spacing))
    y0 = max(0, int(min(y for x, y in points) - spacing * 6))
    y1 = min(height, int(max(y for x, y in points) + spacing * 6))
    strip = gray[y0:y1, x0:x1]
    face = "Bravura"
    examples = [(x - x0, y - y0) for c, x, y in native if c == 0xE0A4]
    if len(examples) >= 4:
        ratings = {}
        for name in ("Bravura", "Leland"):
            pattern, dx, dy = glyph(0xE0A4, round(4 * spacing), name)
            scores = []
            for x, y in examples[:: max(1, len(examples) // 24)][:24]:
                left, top = round(x - dx), round(y - dy)
                pad = max(2, round(0.30 * spacing))
                patch = strip[
                    max(0, top - pad) : top + pattern.shape[0] + pad,
                    max(0, left - pad) : left + pattern.shape[1] + pad,
                ]
                if all(a >= b for a, b in zip(patch.shape, pattern.shape)):
                    scores.append(
                        float(
                            cv2.matchTemplate(
                                patch, pattern, cv2.TM_CCOEFF_NORMED
                            ).max()
                        )
                    )
            ratings[name] = np.median(scores) if scores else 0
        face = max(ratings, key=ratings.get)
    symbols = []
    # 有的出版物给八度数字和符头使用不同字体。_Some editions use different fonts for octave numerals and noteheads.
    # 用两款已安装的音乐字体核对候选位置附近的字形。_Check each small candidate region with both music fonts.
    for hx, hy in octave_hints:
        if not x0 <= hx < x1 or not y0 <= hy < y1:
            continue
        left, top = max(0, round(hx - 2.3 * spacing)), max(0, round(hy - 2.7 * spacing))
        sample = gray[top : round(hy + 2.7 * spacing), left : round(hx + 2.3 * spacing)]
        best = (0, 0, 0)
        for name in ("Bravura", "Leland"):
            for scale in (1.0, 1.2):
                numeral, dx, dy = glyph(0xE510, round(4 * spacing * scale), name)
                if any(a > b for a, b in zip(numeral.shape, sample.shape)):
                    continue
                _, value, _, (ix, iy) = cv2.minMaxLoc(
                    cv2.matchTemplate(sample, numeral, cv2.TM_CCOEFF_NORMED)
                )
                best = max(best, (value, left + ix + dx, top + iy + dy))
        if best[0] >= 0.91:
            symbols.append((0xE510, best[1], best[2], best[0]))
    for original_spacing, pattern in numerals:
        ratio = spacing / original_spacing
        if not 0.65 <= ratio <= 1.55:
            continue
        sample = cv2.resize(pattern, None, fx=ratio, fy=ratio)
        if min(sample.shape) < 4 or any(
            a >= b for a, b in zip(sample.shape, strip.shape)
        ):
            continue
        response = cv2.matchTemplate(strip, sample, cv2.TM_CCOEFF_NORMED)
        yy, xx = np.nonzero(
            (response > 0.79)
            & (response == cv2.dilate(response, np.ones((3, 3), np.uint8)))
        )
        for y, x in zip(yy.tolist(), xx.tolist()):
            symbols.append(
                (
                    0xE883,
                    int(x + x0 + sample.shape[1] / 2),
                    int(y + y0 + sample.shape[0] / 2),
                    float(response[y, x]),
                )
            )
    # 谱线穿过符头会增加墨迹，故分别渲染线上和间内的符头。_Render heads on lines and in spaces to account for staff ink.
    kernel = np.ones((3, 3), dtype=np.uint8)
    for code in (
        *HEAD,
        0xE260,
        0xE261,
        0xE262,
        0xE263,
        0xE264,
        0xE240,
        0xE241,
        0xE242,
        0xE243,
        0xE244,
        0xE245,
        0xE510,
    ):
        best = []
        for factor in (0.85, 0.94, 1.03):
            pattern, dx, dy = glyph(code, round(4 * spacing * factor), face)
            if min(pattern.shape) < 3 or any(
                a >= b for a, b in zip(pattern.shape, strip.shape)
            ):
                continue
            variants = [pattern]
            if code in HEAD:
                for on_line in (True, False):
                    sample = pattern.copy()
                    for step in (-1, 0, 1):
                        offset = round(dy + (step + (0 if on_line else 0.5)) * spacing)
                        if 0 <= offset < sample.shape[0]:
                            sample[max(0, offset - 1) : offset + 1, :] = 255
                    variants.append(sample)
            cutoff = 0.76 if code in HEAD else 0.78
            for sample in variants:
                response = cv2.matchTemplate(strip, sample, cv2.TM_CCOEFF_NORMED)
                maxima = (response >= cutoff) & (
                    response == cv2.dilate(response, kernel)
                )
                yy, xx = np.nonzero(maxima)
                for y, x in zip(yy.tolist(), xx.tolist()):
                    best.append(
                        (float(response[y, x]), int(x + x0 + dx), int(y + y0 + dy))
                    )
        accepted = []
        for rating, x, y in sorted(best, reverse=True):
            if any(
                abs(x - a) < 0.48 * spacing and abs(y - b) < 0.32 * spacing
                for a, b, _ in accepted
            ):
                continue
            accepted.append((x, y, rating))
        symbols.extend((code, x, y, quality) for x, y, quality in accepted)
    # 符干与空心、实心符头的范围可能重叠。_Stems and open or filled noteheads may overlap.
    # 每处只保留最佳匹配。_Keep only the best match at each location.
    unique = []
    for code, x, y, rating in sorted(symbols, key=lambda hit: -hit[3]):
        if (code in HEAD or code == 0xE510) and any(
            (c in HEAD if code in HEAD else c == code)
            and abs(x - px) < 0.55 * spacing
            and abs(y - py) < 0.32 * spacing
            for c, px, py, _ in unique
        ):
            continue
        if code == 0xE510 and not any(
            abs(x - hx) < 1.25 * spacing and abs(y - hy) < 1.8 * spacing
            for hx, hy in octave_hints
        ):
            continue
        unique.append((code, x, y, rating))
    count, labels, stats, centers = cv2.connectedComponentsWithStats(
        (strip > 110).astype(np.uint8), 8
    )
    for i in range(1, count):
        x, y, w, h, area = stats[i]
        if (
            0.18 * spacing <= w <= 0.52 * spacing
            and 0.18 * spacing <= h <= 0.52 * spacing
            and 0.65 < w / h < 1.5
            and area > 0.56 * w * h
        ):
            cx, cy = centers[i]
            unique.append((0xE1E7, round(x0 + cx - w / 2), round(y0 + cy), 1.0))
    return unique


class RasterLines:
    """按谱线间距从扫描图读取竖直符干和相邻符杠。_Read vertical stems and adjacent beams at the scanned staff scale."""

    def __init__(self, page, spacing):
        from collections import defaultdict

        with Image.open(page) as image:
            self.ink = (np.array(image.convert("L")) < 162).astype(np.uint8)
        kernel = np.ones((max(3, round(1.9 * spacing)), 1), np.uint8)
        vertical = cv2.morphologyEx(self.ink, cv2.MORPH_OPEN, kernel)
        count, _, stats, _ = cv2.connectedComponentsWithStats(vertical)
        self.stems = defaultdict(list)
        self.detected = {}
        self.grace_stems = set()
        self.widths = {}
        self.spacing = spacing
        for x, y, w, h, area in stats[1:]:
            if (
                not 1 <= w <= max(3, 0.46 * spacing)
                or not 1.9 * spacing < h < 17 * spacing
            ):
                continue
            cx = x + (w - 1) / 2
            self.stems[int(cx) // 16].append((cx, y, y + h - 1))

    def head_shape(self, code, x, y, spacing):
        if code not in (0xE0A3, 0xE0A4):
            return code
        # 谱线可能穿过空心符头。_A staff line can cross an open notehead.
        # 在符头内部沿谱线上下两侧采样。_Sample inside the head above and below the line.
        yy = np.rint(y + spacing * np.array([-0.19, -0.12, 0.12, 0.19])).astype(int)
        xx = np.rint(x + spacing * np.array([0.43, 0.55, 0.67, 0.79])).astype(int)
        if (
            xx.min() < 0
            or yy.min() < 0
            or xx.max() >= self.ink.shape[1]
            or yy.max() >= self.ink.shape[0]
        ):
            return code
        white = 1 - self.ink[np.ix_(yy, xx)]
        if not white.any():
            return 0xE0A4
        if white.sum() >= 9 and white[:2].any() and white[2:].any():
            return 0xE0A3
        return code

    def slashed(self, cx, y, tip, spacing):
        return (round(cx), round(tip)) in self.grace_stems

    def stem(self, x, y, s):
        if (x, y) in self.detected:
            return self.detected[x, y]
        choices = []
        for k in range(int(x - 0.35 * s) // 16, int(x + 1.7 * s) // 16 + 1):
            for cx, top, bottom in self.stems.get(k, ()):
                if top > y + 0.49 * s or bottom < y - 0.49 * s:
                    continue
                direction = "up" if cx > x + 0.55 * s else "down"
                dx = abs(cx - x - (1.14 * s if direction == "up" else 0.10 * s))
                if dx > 0.48 * s:
                    continue
                tip = top if direction == "up" else bottom
                if (y - tip if direction == "up" else tip - y) < 1.3 * s:
                    continue
                choices.append((dx, cx, tip, direction))
        if not choices:
            return None
        _, cx, tip, direction = min(choices)
        counts = []
        for side in (-1, 1):
            profiles = []
            for offset in (0.64, 0.88, 1.14):
                xx = round(cx + side * offset * s)
                lo = max(0, round(tip - 2.7 * s))
                hi = min(self.ink.shape[0], round(tip + 2.7 * s))
                if xx < 0 or xx >= self.ink.shape[1] or hi <= lo:
                    continue
                curve = self.ink[lo:hi, xx]
                starts = np.flatnonzero(np.diff(np.r_[0, curve, 0].astype(int)) == 1)
                ends = np.flatnonzero(np.diff(np.r_[0, curve, 0].astype(int)) == -1)
                bands = [
                    lo + (a + b) / 2
                    for a, b in zip(starts, ends)
                    if 0.22 * s < b - a < 0.94 * s
                ]
                closest = min((abs(yy - tip) for yy in bands), default=9 * s)
                if closest > 0.64 * s:
                    profiles.append(0)
                    continue
                profiles.append(
                    sum(
                        -0.6 * s
                        < (yy - tip) * (1 if direction == "up" else -1)
                        < 2.5 * s
                        for yy in bands
                    )
                )
            if profiles:
                counts.append(sorted(profiles)[len(profiles) // 2])
        return cx, tip, direction, min(4, max(counts, default=0))


def graph_heads(system, paths, spacing):
    """使用识别到的符头和实际相连的符干。_Use detected noteheads and their connected stems.
    即使转录时丢弃了和弦，也保留这些信息。_Keep this evidence even for chords lost in transcription.
    """
    from collections import defaultdict
    import re

    sig = system.find("sig")
    if sig is None:
        return []
    from staff_evidence import line_y

    baselines = {
        staff.get("id"): staff.findall("lines/line")[-1]
        for staff in system.findall("part/staff")
        if len(staff.findall("lines/line")) == 5
    }
    nodes = {n.get("id"): n for n in sig.findall("inters/*")}
    beams = defaultdict(set)
    flags = {}
    attachments = {}
    for rel in sig.findall("relations/relation"):
        sid = rel.get("target")
        source = rel.get("source")
        if rel.find("beam-stem") is not None:
            beams[sid].add(source)
        if rel.find("flag-stem") is not None and source in nodes:
            match = re.search(r"FLAG_(\d)", nodes[source].get("shape", ""))
            bounds = nodes[source].find("bounds")
            if (
                match
                and bounds is not None
                and float(bounds.get("h"))
                > max(1.35 * spacing, 1.08 * float(bounds.get("w")))
            ):
                flags[sid] = int(match[1])
        head = rel.find("head-stem")
        if head is not None:
            attachments[source] = (sid, head.get("head-side"))
    result = []
    shapes = {
        "NOTEHEAD_BLACK": 0xE0A4,
        "NOTEHEAD_VOID": 0xE0A3,
        "WHOLE_NOTE": 0xE0A2,
        "NOTEHEAD_BLACK_SMALL": 0xE0A4,
        "NOTEHEAD_VOID_SMALL": 0xE0A3,
        "TUPLET_THREE": 0xE883,
        "FLAT": 0xE260,
        "NATURAL": 0xE261,
        "SHARP": 0xE262,
        "DOUBLE_FLAT": 0xE264,
        "DOUBLE_SHARP": 0xE263,
    }
    for hid, n in nodes.items():
        if n.tag == "key-alter":
            continue
        code = shapes.get(n.get("shape"))
        b = n.find("bounds")
        if (
            code is None
            or b is None
            or float(n.get("ctx-grade", n.get("grade", "0")))
            < (
                0.42
                if hid in attachments
                and attachments[hid][0] in flags
                and code in HEAD
                and float(b.get("w")) < 1.15 * spacing
                else 0.54
            )
        ):
            continue
        x, y = (
            round(float(b.get("x"))),
            round(float(b.get("y")) + (float(b.get("h")) - 1) / 2),
        )
        baseline = baselines.get(n.get("staff"))
        if baseline is not None and n.get("pitch") is not None:
            center = line_y(baseline, x) - (4 - float(n.get("pitch"))) * spacing / 2
            if abs(center - y) < 0.7 * spacing:
                y = round(center)
        if code == 0xE883:
            x += round(float(b.get("w")) / 2)
        code = paths.head_shape(code, x, y, spacing)
        result.append((code, x, y))
        if code in HEAD:
            paths.widths[x, y] = float(b.get("w"))
        if hid not in attachments:
            continue
        sid, side = attachments[hid]
        if sid not in nodes:
            continue
        median = nodes[sid].find("median")
        if median is None:
            continue
        top, bottom = sorted((float(p.get("y")), float(p.get("x"))) for p in median)
        tip, cx = top if side == "RIGHT" else bottom
        paths.detected[x, y] = (
            cx,
            tip,
            "up" if side == "RIGHT" else "down",
            max(len(beams[sid]), flags.get(sid, 0)),
        )
        if sid in flags:
            result.append(
                (
                    0xE240 + 2 * (flags[sid] - 1) + (side != "RIGHT"),
                    round(cx),
                    round(tip),
                )
            )
    return result


def combine_heads(optical, native, spacing):
    found = list(native)
    for c, x, y in optical:
        if c in HEAD and any(
            n in HEAD and abs(x - xx) < 0.6 * spacing and abs(y - yy) < 0.34 * spacing
            for n, xx, yy in native
        ):
            continue
        found.append((c, x, y))
    return found
