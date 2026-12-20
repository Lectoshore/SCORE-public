"""按列读取对齐的简谱，保留二维坐标。_Read aligned jianpu columns and keep each symbol’s coordinates."""

from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from math import log
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat
from exchange import JP_PITCH, decode_pitch, reset_length_notation
from tonality import attrs_of, from_name, set_key

BASE = Path(__file__).resolve().parent
DARK = re.compile(b"\xff+")
SIGNS = {
    "\ued60": "b",
    "\ue260": "b",
    "\ued62": "#",
    "\ue262": "#",
    "\ued61": "n",
    "\ue261": "n",
}


def place_overlay_graces(root):
    """Dolce 有时将下一声部的倚音写在 backup 前。_Dolce may place the next voice’s grace notes before backup.
    把起始倚音移回所属声部。_Move leading grace notes back to their own voice.
    """
    moved = 0
    for bar in root.findall("part/measure"):
        items = list(bar)
        cursor = 0
        for i, node in enumerate(items):
            length = int(node.findtext("duration", "0"))
            if node.tag == "backup":
                first = i
                while (
                    first
                    and items[first - 1].tag == "note"
                    and items[first - 1].find("grace") is not None
                ):
                    first -= 1
                following = next(
                    (
                        n
                        for n in items[i + 1 :]
                        if n.tag in {"note", "backup", "forward"}
                    ),
                    None,
                )
                if (
                    first < i
                    and first
                    and cursor == length
                    and following is not None
                    and following.tag == "note"
                ):

                    def lane(n):
                        return n.findtext("staff", "1"), n.findtext("voice")

                    if (
                        following.find("grace") is None
                        and following.find("chord") is None
                        and following.findtext("voice")
                        and items[first - 1].tag == "note"
                        and lane(items[first - 1]) != lane(following)
                        and all(
                            lane(g) == lane(following)
                            and g.find("grace").get("steal-time-previous") is None
                            for g in items[first:i]
                        )
                    ):
                        bar.remove(node)
                        bar.insert(list(bar).index(items[first]), node)
                        moved += i - first
                cursor -= length
            elif (
                node.tag == "forward"
                or node.tag == "note"
                and node.find("chord") is None
            ):
                cursor += length
    return moved


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    r: int
    b: int

    @property
    def w(self):
        return self.r - self.x

    @property
    def h(self):
        return self.b - self.y

    @property
    def cx(self):
        return (self.x + self.r) / 2

    @property
    def cy(self):
        return (self.y + self.b) / 2


def components(mask):
    # 按八连通规则合并相邻行的水平线段。_Merge horizontal runs on adjacent rows using eight-connectivity.
    width, height = mask.size
    data = mask.tobytes()
    previous, bounds, parents = [], [], []

    def root(n):
        while parents[n] != n:
            parents[n] = parents[parents[n]]
            n = parents[n]
        return n

    for y in range(height):
        current = []
        cursor = 0
        for m in DARK.finditer(data[y * width : (y + 1) * width]):
            x, r = m.span()
            while cursor < len(previous) and previous[cursor][1] < x:
                cursor += 1
            overlaps = []
            for j in range(cursor, len(previous)):
                a, b, k = previous[j]
                if a > r:
                    break
                overlaps.append(root(k))
            if overlaps:
                ident = overlaps[0]
                for k in overlaps[1:]:
                    if k != ident:
                        parents[k] = ident
                box = bounds[ident]
                box[0], box[2], box[3] = min(box[0], x), max(box[2], r), y + 1
            else:
                ident = len(parents)
                if ident >= 120000:
                    raise ValueError("页面噪点过多，请裁出谱行或提高扫描对比度。")
                parents.append(ident)
                bounds.append([x, y, r, y + 1])
            current.append((x, r, ident))
        previous = current
    for i, b in enumerate(bounds):
        top = root(i)
        if i != top:
            q = bounds[top]
            q[:] = [min(b[0], q[0]), min(b[1], q[1]), max(b[2], q[2]), max(b[3], q[3])]
    return [
        Box(*b)
        for i, b in enumerate(bounds)
        if parents[i] == i and (b[2] - b[0]) * (b[3] - b[1]) >= 4
    ]


def normalized(mask):
    return mask.resize((20, 28), Image.Resampling.BILINEAR)


@lru_cache(maxsize=8)
def prototypes(chars):
    fonts = [
        Path("/usr/share/fonts/truetype") / family / name
        for family, name in (
            ("dejavu", "DejaVuSans.ttf"),
            ("dejavu", "DejaVuSans-Bold.ttf"),
            ("dejavu", "DejaVuSerif.ttf"),
            ("liberation2", "LiberationSans-Regular.ttf"),
            ("liberation2", "LiberationSerif-Regular.ttf"),
        )
    ]
    templates = []
    symbols = [(p, c, c) for p in fonts if p.exists() for c in chars if c not in "#bn"]
    if any(c in chars for c in "#bn"):
        symbols.extend(
            (BASE / "tools/dolce/Bravura.otf", orig, c)
            for orig, c in SIGNS.items()
            if c in chars
        )
        symbols.extend(
            (p, c, c) for p in fonts if p.exists() for c in ("b", "#") if c in chars
        )
    for p, s, c in symbols:
        font = ImageFont.truetype(str(p), 54)
        canvas = Image.new("L", (220, 240))
        draw = ImageDraw.Draw(canvas)
        draw.text((50, 120), s, font=font, anchor="ls", fill=255)
        extent = canvas.getbbox()
        if extent:
            glyph = canvas.crop(extent).point(lambda v: 255 if v > 95 else 0)
            templates.append((c, glyph.width / glyph.height, normalized(glyph)))
    return templates


def identify(mask, b, chars):
    tile = normalized(mask.crop((b.x, b.y, b.r, b.b)))
    best = (10, None)
    for c, ratio, img in prototypes(chars):
        shape = abs(log(b.w / b.h / ratio))
        if shape > 0.68:
            continue
        dist = (
            ImageStat.Stat(ImageChops.difference(tile, img)).mean[0] / 255
            + 0.14 * shape
        )
        if dist < best[0]:
            best = (dist, c)
    return best


class PrintedPage:
    def __init__(self, page):
        self.mask = page.convert("L").point(lambda v: 255 if v < 155 else 0)
        self.boxes = components(self.mask)
        if len(self.boxes) > 24000:
            raise ValueError("页面符号过密，请将谱页裁成多个谱行。")
        self.labels = {}

    def glyph(self, box, chars):
        key = (box, chars)
        if key not in self.labels:
            self.labels[key] = identify(self.mask, box, chars)
        return self.labels[key]

    def key_headers(self):
        # 用等号的平行线定位调号，不受缩放影响。_Use the two parallel strokes of '=' to locate the key at any scale.
        # 单独读升降号。_Read the accidental separately.
        # OCR 可能将它并入音名或拍号。_OCR can merge it with the note name or meter.
        strokes = [
            b
            for b in self.boxes
            if 4 <= b.w <= self.mask.width * 0.08 and b.w > 2.4 * b.h
        ]
        result = []
        bins = defaultdict(list)
        for b in strokes:
            bins[b.x // 6].append(b)
        for a in strokes:
            shift = round(0.10 * a.w) + 2
            for b in (
                b
                for i in range((a.x - shift) // 6, (a.x + shift) // 6 + 1)
                for b in bins[i]
            ):
                if not (
                    a.b < b.y
                    and 0.12 * a.w < b.cy - a.cy < 0.70 * a.w
                    and abs(a.cx - b.cx) < 0.08 * a.w + 1
                    and abs(a.w - b.w) < 0.12 * a.w + 1
                ):
                    continue
                cy = (a.cy + b.cy) / 2
                plausible = [
                    q
                    for q in self.boxes
                    if a.w * 0.65 < q.h < a.w * 2 and abs(q.cy - cy) < a.w * 0.8
                ]
                left = [q for q in plausible if 0 <= a.x - q.r < a.w * 1.4]
                right = sorted(
                    (q for q in plausible if -1 <= q.x - a.r < a.w * 3),
                    key=lambda q: q.x,
                )
                if not left or not right:
                    continue
                degree = max(left, key=lambda q: q.r)
                ds, number = self.glyph(degree, "16")
                if ds > 0.25:
                    continue
                accidental = ""
                sign, mark = self.glyph(right[0], "#b")
                letter_score, letter = self.glyph(right[0], "ABCDEFG")
                if sign < 0.30 and sign < letter_score and len(right) > 1:
                    accidental = mark
                    letter_score, letter = self.glyph(right[1], "ABCDEFG")
                if letter_score > 0.25:
                    continue
                if (
                    not accidental
                    and len(right) > 1
                    and right[1].x - right[0].r < 0.23 * degree.h
                ):
                    sc, m = self.glyph(right[1], "#b")
                    if sc < 0.24:
                        accidental = m
                name = letter + accidental + ("m" if number == "6" else "")
                try:
                    from_name(name)
                except ValueError:
                    continue
                result.append((degree.x, cy, name))
        return sorted(result, key=lambda k: (k[1], k[0]))

    def meters(self, keys):
        meters = []
        for x, y, _ in keys:
            for line in self.boxes:
                if not (
                    line.w > 3 * line.h
                    and 0 < line.x - x < 0.23 * self.mask.width
                    and abs(line.cy - y) < line.w * 0.55
                    and 5 < line.w < self.mask.width * 0.045
                ):
                    continue
                digits = [
                    q
                    for q in self.boxes
                    if abs(q.cx - line.cx) < 0.3 * line.w
                    and 0.75 * line.w < q.h < 2 * line.w
                ]
                above = [q for q in digits if 0 <= line.y - q.b < 0.55 * line.w]
                below = [q for q in digits if 0 <= q.y - line.b < 0.55 * line.w]
                if not above or not below:
                    continue
                a, beat = self.glyph(above[0], "123456789")
                b, unit = self.glyph(below[0], "248")
                if a < 0.22 and b < 0.22:
                    meters.append((beat, unit))
                    break
        return meters

    def systems(self, marks=(), words=()):
        width = self.mask.width
        digits = {}
        for b in self.boxes:
            if (
                max(7, 0.004 * width) <= b.h <= max(35, 0.085 * width)
                and 0.32 < b.w / b.h < 0.98
            ):
                score, char = self.glyph(b, "01234567")
                if score < 0.265:
                    digits[b] = char
        if not digits:
            return []
        heights = Counter(b.h for b in digits)
        h = max(
            heights, key=lambda n: sum(heights[i] for i in range(max(1, n - 1), n + 2))
        )
        text_boxes = [(x, y, r, b) for x, y, r, b, t in words if "=" in t]
        digits = {
            b: c
            for b, c in digits.items()
            if 0.80 * h <= b.h <= 1.20 * h
            and not any(
                x - 0.4 * h < b.cx < x + 4.4 * h and abs(y - b.cy) < 0.82 * h
                for x, y, _ in marks
            )
            and not any(
                x - 1 <= b.cx <= r + 1 and top - 1 <= b.cy <= bottom + 1
                for x, top, r, bottom in text_boxes
            )
        }
        lines = sorted(
            (b for b in self.boxes if 1.38 * h < b.h < 3.1 * h and b.w < 0.22 * h),
            key=lambda b: b.cy,
        )
        groups = []
        for line in lines:
            if not groups or abs(groups[-1][0].cy - line.cy) > 0.35 * h:
                groups.append([])
            groups[-1].append(line)
        systems = []
        for row in groups:
            cy = sum(b.cy for b in row) / len(row)
            ends = []
            for x in sorted(b.cx for b in row):
                if not ends or x - ends[-1] > 0.6 * h:
                    ends.append(x)
            base = sorted(
                (b for b in digits if abs(b.cy - cy) < 0.4 * h and b.cx < ends[-1]),
                key=lambda q: q.cx,
            )
            if len(base) < 2:
                continue
            if ends[0] < base[0].cx:
                ends = ends[1:]
            if not ends:
                continue
            start = base[0].x
            cols = []
            for bottom in base:
                stack = [bottom]
                for q in sorted(digits, key=lambda z: -z.cy):
                    if (
                        abs(q.cx - bottom.cx) < 0.35 * h
                        and 0.7 * h < stack[-1].cy - q.cy < 2.5 * h
                    ):
                        stack.append(q)
                cols.append([(q, digits[q]) for q in stack])
            systems.append((cy, h, ends, start, cols))
        return systems

    def read(self, root, changes, systems, meter, offset=0):
        """按列还原各声部节奏一致的音符。_Reconstruct note columns where voices share a rhythm.
        谱行时值不符或识读不全时放弃。_Reject unbalanced systems and partial readings.
        """
        if len(root.findall("part")) != 1 or not systems:
            return None
        if len(root.findall("part/measure")) > 512:
            return None
        pitch_count, bar_number, measures = 0, 0, []
        for cy, h, ends, start, columns in systems:
            digit_boxes = {b for col in columns for b, _ in col}
            dots = [
                b
                for b in self.boxes
                if 0.10 * h <= b.h <= 0.36 * h
                and 0.65 < b.w / b.h < 1.5
                and abs(b.cy - cy) < 10 * h
            ]
            beams = [
                b
                for b in self.boxes
                if b.w >= 0.47 * h
                and b.h < 0.14 * h + 1
                and cy + 0.48 * h < b.cy < cy + 1.85 * h
            ]
            dashes = [
                b
                for b in self.boxes
                if 0.23 * h <= b.w <= 0.78 * h
                and b.w >= 1.75 * b.h
                and abs(b.cy - cy) < 0.29 * h
            ]
            events = []
            for end in ends:
                if bar_number in changes:
                    fifths, mode = from_name(changes[bar_number])
                carry = {}
                measure = ET.Element("measure", number=str(offset + bar_number + 1))
                if bar_number in changes:
                    set_key(attrs_of(measure), fifths, mode)
                span = [c for c in columns if start - 0.5 * h < c[0][0].cx < end]
                if not span:
                    return None
                total = Fraction()
                for j, col in enumerate(span):
                    bottom = col[0][0]
                    center = bottom.cx
                    next_x = span[j + 1][0][0].x if j + 1 < len(span) else end
                    levels = sum(b.x - 1 <= center <= b.r + 1 for b in beams)
                    dotted = any(
                        0 <= q.x - bottom.r <= 0.38 * h
                        and abs(q.cy - bottom.cy) < 0.21 * h
                        for q in dots
                    )
                    length = Fraction(1, 2**levels) * (Fraction(3, 2) if dotted else 1)
                    length += sum(bottom.r + 0.2 * h < b.cx < next_x for b in dashes)
                    if length * 96 != int(length * 96) or length <= 0 or length > 32:
                        return None
                    total += length
                    pitches = []
                    for idx, (b, c) in enumerate(col):
                        if c == "0":
                            if len(col) > 1:
                                return None
                            continue
                        nearby = sorted(
                            (q for q in dots if abs(q.cx - b.cx) < 0.25 * h),
                            key=lambda q: q.cy,
                        )
                        runs = []
                        for q in nearby:
                            if not runs or q.cy - runs[-1][-1].cy > 0.54 * h:
                                runs.append([])
                            runs[-1].append(q)
                        own = []
                        for run in runs:
                            owner = min(
                                col,
                                key=lambda item: min(
                                    abs(run[-1].cy - item[0].y),
                                    abs(run[0].cy - item[0].b),
                                ),
                            )[0]
                            if owner == b:
                                own.extend(run)
                        upper = sum(0 < b.y - q.cy < 1.40 * h for q in own)
                        lower = sum(
                            0 < q.cy - b.b < (1.45 + levels * 0.24) * h for q in own
                        )
                        sign = ""
                        neighbors = [
                            q
                            for q in self.boxes
                            if q not in digit_boxes
                            and 0 <= b.x - q.r < 0.35 * h
                            and 0.51 * h < q.h < 1.5 * h
                            and abs(q.cy - b.cy) < 0.75 * h
                        ]
                        for q in neighbors:
                            distance, sym = self.glyph(q, "#bn")
                            if distance < 0.32:
                                sign = sym
                                break
                        token = sign + c + "'" * upper + "," * lower
                        pitch, _ = decode_pitch(
                            JP_PITCH.fullmatch(token), "123", fifths, carry, {}
                        )
                        pitches.append(pitch)
                    group = {}
                    for n, pitch in enumerate(pitches or [None]):
                        note = ET.SubElement(measure, "note")
                        if n:
                            ET.SubElement(note, "chord")
                        if pitch:
                            node = ET.SubElement(note, "pitch")
                            ET.SubElement(node, "step").text = pitch[0]
                            if pitch[1]:
                                ET.SubElement(node, "alter").text = str(pitch[1])
                            ET.SubElement(node, "octave").text = str(pitch[2])
                            pitch_count += 1
                            group[pitch] = note
                        else:
                            ET.SubElement(note, "rest")
                        ET.SubElement(note, "duration").text = str(int(length * 96))
                        ET.SubElement(note, "voice").text = "1"
                        try:
                            reset_length_notation(note, length)
                        except ValueError:
                            return None
                    events.append((bottom.cx, group))
                # 选段的末小节可能提前结束。_An excerpt may end with a short measure.
                # 时值须为正且两次独立识读完全一致。_Both readers must agree on the exact positive duration.
                if total != meter:
                    raw = root.findall("part/measure")
                    if (
                        bar_number != sum(len(s[2]) for s in systems) - 1
                        or bar_number != len(raw) - 1
                        or not 0 < total < meter
                    ):
                        return None
                    last = raw[-1]
                    divs = [
                        int(v.text)
                        for v in root.findall("part/measure/attributes/divisions")
                    ]
                    if (
                        not divs
                        or last.find("backup") is not None
                        or last.find("forward") is not None
                    ):
                        return None
                    native = sum(
                        Fraction(int(n.findtext("duration", "0")), divs[-1])
                        for n in last.findall("note")
                        if n.find("chord") is None
                    )
                    if native != total:
                        return None
                    measure.set("implicit", "yes")
                measures.append(measure)
                start = end
                bar_number += 1
            self.connect_curves(events, cy, h)
        if not pitch_count:
            return None
        return measures

    def connect_curves(self, events, cy, h):
        for (left, first), (right, second) in zip(events, events[1:]):
            if not first or not second:
                continue
            for box in self.boxes:
                if not (
                    0.13 * h < box.h < 1.55 * h
                    and box.w > 1.6 * box.h
                    and abs(box.x - left) < 0.65 * h
                    and abs(box.r - right) < 0.65 * h
                    and abs(box.cy - cy) < 8 * h
                ):
                    continue
                edge = 0.13 * box.w

                def center(x):
                    ink = self.mask.crop((x, box.y, x + 1, box.b)).getbbox()
                    return (ink[1] + ink[3]) / 2 if ink else None

                a, b, c = (
                    center(round(x)) for x in (box.x + edge, box.cx, box.r - edge)
                )
                if (
                    None in (a, b, c)
                    or abs(a - c) > 0.55 * box.h
                    or abs(b - (a + c) / 2) < 0.29 * box.h
                ):
                    continue
                shared = first.keys() & second.keys()
                if shared:
                    for pitch in shared:
                        for note, kind in (
                            (first[pitch], "start"),
                            (second[pitch], "stop"),
                        ):
                            at = (
                                list(note).index(note.find("duration"))
                                + 1
                                + len(note.findall("tie"))
                            )
                            note.insert(at, ET.Element("tie", type=kind))
                            notation = note.find("notations")
                            if notation is None:
                                notation = ET.SubElement(note, "notations")
                            ET.SubElement(notation, "tied", type=kind)
                else:
                    for group, kind in ((first, "start"), (second, "stop")):
                        note = next(iter(group.values()))
                        notation = note.find("notations")
                        if notation is None:
                            notation = ET.SubElement(note, "notations")
                        ET.SubElement(notation, "slur", type=kind, number="1")
                break


def replace_columns(root, measures):
    part = root.find("part")
    original = part.findall("measure")
    old = original[0].find("attributes")
    attrs = attrs_of(measures[0])
    div = ET.Element("divisions")
    div.text = "96"
    attrs.insert(0, div)
    if old is not None:
        for n in old:
            if n.tag not in {"key", "divisions"}:
                attrs.append(deepcopy(n))
    for direction in reversed(original[0].findall("direction")):
        if direction.find("direction-type/metronome") is not None:
            measures[0].insert(1, deepcopy(direction))
    for bar in original:
        part.remove(bar)
    part.extend(measures)


def rhythm_from_columns(root, measures, meter):
    raw = root.findall("part/measure")
    if len(raw) != len(measures):
        return
    div = 1
    for old, new in zip(raw, measures):
        div = int(old.findtext("attributes/divisions", str(div)))
        a, b = old.findall("note"), new.findall("note")
        if (
            old.find("backup") is not None
            or old.find("forward") is not None
            or len(a) != len(b)
        ):
            continue
        if any(
            n.find("chord") is not None
            or m.find("chord") is not None
            or (n.find("rest") is None) != (m.find("rest") is None)
            for n, m in zip(a, b)
        ):
            continue
        if sum(Fraction(int(n.findtext("duration", "0")), div) for n in a) == meter:
            continue
        lengths = [Fraction(int(m.findtext("duration")), 96) for m in b]
        if any((length * div).denominator != 1 for length in lengths):
            continue
        for n, length in zip(a, lengths):
            n.find("duration").text = str(int(length * div))
            reset_length_notation(n, length)


def numbered_octaves(root, measures, meter):
    """核对数字上下的八度点。_Reconcile octave dots above and below each digit.
    只处理完整对齐的单声部小节。_Process only complete, aligned monophonic measures.
    """
    bars = root.findall("part/measure")
    if not measures or len(bars) != len(measures):
        return
    div = 1
    for bar, printed in zip(bars, measures):
        div = int(bar.findtext("attributes/divisions", str(div)))
        raw, visible = bar.findall("note"), printed.findall("note")
        if bar.find("backup") is not None or bar.find("forward") is not None:
            continue
        if len(raw) != len(visible):
            # 还原号误读成休止符会让后续整句错位。_Mistaking a natural for a rest can shift the entire next phrase.
            span = sum(Fraction(int(n.findtext("duration", "0")), div) for n in raw)
            durations = [
                Fraction(int(n.findtext("duration")), 96) * div for n in visible
            ]
            if (
                span != meter
                and all(d.denominator == 1 for d in durations)
                and all(
                    c.tag in {"attributes", "print", "direction", "note", "barline"}
                    for c in bar
                )
            ):
                at = list(bar).index(raw[0]) if raw else len(bar)
                for n in raw:
                    bar.remove(n)
                for i, (note, d) in enumerate(zip(visible, durations)):
                    n = deepcopy(note)
                    n.find("duration").text = str(int(d))
                    bar.insert(at + i, n)
            continue
        if any(
            a.find("chord") is not None
            or b.find("chord") is not None
            or a.findtext("pitch/step") != b.findtext("pitch/step")
            for a, b in zip(raw, visible)
        ):
            continue
        for a, b in zip(raw, visible):
            octave = a.find("pitch/octave")
            if octave is not None:
                octave.text = b.findtext("pitch/octave")
