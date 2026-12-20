"""解析音高前，先定位谱面上的首调调号。_Locate printed movable-do key markings before decoding pitches."""

import csv
import io
import re
import subprocess
import xml.etree.ElementTree as ET

from PIL import Image
from exchange import JP_PITCH, decode_pitch, get_pitch, printable
from tonality import KEYS, MINOR_KEYS, attrs_of, from_name, set_key


def pdf_words(source, page, size):
    out = subprocess.run(
        ["pdftotext", "-f", str(page), "-l", str(page), "-bbox", source, "-"],
        capture_output=True,
        timeout=25,
    )
    if out.returncode or len(out.stdout) > 4_000_000:
        return []
    try:
        node = ET.fromstring(out.stdout).find(".//{*}page")
        if node is None:
            return []
        sx, sy = size[0] / float(node.get("width")), size[1] / float(node.get("height"))
        return [
            (
                float(w.get("xMin")) * sx,
                float(w.get("yMin")) * sy,
                float(w.get("xMax")) * sx,
                float(w.get("yMax")) * sy,
                w.text,
            )
            for w in node.findall(".//{*}word")
            if w.text
        ]
    except (ValueError, ET.ParseError, ZeroDivisionError):
        return []


def image_words(path):
    raw = subprocess.run(
        ["tesseract", str(path), "stdout", "-l", "eng", "--psm", "11", "tsv"],
        capture_output=True,
        timeout=60,
        check=True,
    ).stdout
    words = []
    for w in csv.DictReader(
        io.StringIO(raw.decode("utf-8", "replace")),
        delimiter="\t",
        quoting=csv.QUOTE_NONE,
    ):
        if w.get("level") == "5" and w.get("text"):
            x, y, width, height = (
                int(w[k]) for k in ("left", "top", "width", "height")
            )
            words.append((x, y, x + width, y + height, w["text"]))
    return words


ANCHOR = re.compile(r"([16])\s*=\s*([#b]?)([A-G])([#b]?)(?![A-Za-z])")


def anchors(words):
    # PDF 可能把 1=D 拆成三个词。_A PDF can split 1=D into three tokens.
    # 图像识别可能把“转”字并入调号。_OCR can merge the character 转 into the key marking.
    lines = []
    for x, y, right, bottom, s in sorted(words, key=lambda w: (w[1], w[0])):
        mid, height = (y + bottom) / 2, bottom - y
        row = next(
            (r for r in reversed(lines) if abs(r[0] - mid) <= 0.53 * height), None
        )
        if row is None:
            row = (mid, [])
            lines.append(row)
        row[1].append((x, right, height, s))
    found = []
    for mid, spans in lines:
        buffer, positions, end = "", [], -1e6
        for x, right, height, s in sorted(spans):
            if x - end > 0.9 * height:
                buffer += "|"
                positions.append(x)
            s = s.translate(
                str.maketrans(
                    {
                        "♯": "#",
                        "♭": "b",
                        "＝": "=",
                        "１": "1",
                        "６": "6",
                        "\ued60": "b",
                        "\ued62": "#",
                        "\ue260": "b",
                        "\ue262": "#",
                    }
                )
            )
            buffer += s
            positions.extend([x] * len(s))
            end = right
        for m in ANCHOR.finditer(buffer):
            degree, before, letter, after = m.groups()
            key = letter + before + after + ("m" if degree == "6" else "")
            if key not in KEYS + MINOR_KEYS:
                raise ValueError("简谱调号超出可识别范围，请清晰标注 1= 或 6=。")
            found.append((positions[m.start()], mid, key))
    return sorted(found, key=lambda anchor: (anchor[1], anchor[0]))


def bar_rows(image):
    """找出对齐且独立的小节线，包括一细一粗的终止线。_Find aligned, isolated barlines, including thin–thick final pairs."""
    mask = image.convert("L").point(lambda v: 255 if v < 150 else 0)
    cols = mask.transpose(Image.Transpose.TRANSPOSE).tobytes()
    width, height = mask.size
    candidates = {}
    for x in range(2, width - 2):
        for match in re.finditer(b"\xff{12,}", cols[x * height : (x + 1) * height]):
            y, stop = match.span()
            length = stop - y
            if not 0.006 * width < length < 0.075 * width:
                continue
            center = (y + stop) // 2
            gap = max(3, round(length * 0.24))
            if x < gap or x + gap >= width:
                continue
            # 数字、括号和连杠符干中段两侧少有留白。_Digits, brackets and beamed stems rarely have clear margins midway up.
            if any(
                cols[(x + dx) * height + center + dy]
                for dx in (-gap, gap)
                for dy in (-length // 4, 0, length // 4)
            ):
                continue
            key = (y // 3, stop // 3)
            candidates.setdefault(key, []).append(x)
    rows = []
    for (top, bottom), xs in candidates.items():
        length = (bottom - top) * 3
        columns = []
        for x in xs:
            if not columns or x - columns[-1][-1] > max(4, length // 3):
                columns.append([])
            columns[-1].append(x)
        bars = [
            sum(group) / len(group)
            for group in columns
            if group[-1] - group[0] < length * 0.4
        ]
        if not bars:
            continue
        center = 1.5 * (top + bottom)
        rows.append((center, length, bars))
    return rows


def page_schedule(image, marks, measures, inherited, manual=None, words=(), systems=()):
    if not marks:
        if not inherited and not manual:
            raise ValueError(
                "未读到简谱起始调号。请在调性栏指定原谱的调，或上传含 1=D 等谱头的清晰页面。"
            )
        return {0: manual or inherited}
    if systems and sum(len(ends) for _, _, ends, _, _ in systems) == measures:
        changes = {}
        for x, y, name in marks:
            following = next((s for s in systems if s[0] + s[1] * 0.35 >= y), None)
            if following is None:
                raise ValueError("简谱调号出现在最后谱行之后，请核对原页。")
            cy, h, ends, start, columns = following
            first_top = min(q.y for col in columns for q, _ in col)
            above = y < first_top - 2 * h
            before = sum(len(s[2]) for s in systems if s[0] < cy)
            ordinal = before + (0 if above else sum(e < x - 0.2 * h for e in ends))
            if ordinal >= measures or ordinal in changes and name != changes[ordinal]:
                raise ValueError("简谱调号和小节位置有歧义，请按转调位置分段上传。")
            changes[ordinal] = name
        if 0 not in changes:
            if not manual and not inherited:
                raise ValueError("只读到中途转调，请在调性栏指定原谱的起始调。")
            changes[0] = manual or inherited
        if manual:
            changes[0] = manual
        return dict(sorted(changes.items()))
    rows = bar_rows(image) if len(marks) > 1 or inherited else []
    changes = {}
    first_x, first_y, first_key = marks[0]
    # 页眉调号在首个谱行的左上方。_A running key header sits above the first system at the left.
    # 续页首个调号也可能在行内。_A continuation page may first show a key change mid-system.
    # 此时按横坐标定位小节。_Use its horizontal position to find the measure.
    begin = 0
    if (
        not inherited
        or first_x < image.width * 0.16
        and not any(
            y + length / 2 < first_y and len(bars) >= 2 for y, length, bars in rows
        )
    ):
        changes[0] = first_key
        begin = 1
    for x, y, key in marks[begin:]:
        if key == list(changes.values() or [inherited])[-1]:
            continue
        near = [
            (cy, length, bars)
            for cy, length, bars in rows
            if -0.2 * length <= cy - y <= 4 * length and len(bars) >= 1
        ]
        if not near:
            raise ValueError(
                "读到简谱转调，但无法定位到小节。请按转调位置裁成两段，并分别确认起始调。"
            )
        # 同一谱行的小节线等高，优先取较长的一组。_Prefer the tallest set of aligned barlines.
        cy, length, bars = max(near, key=lambda r: (len(r[2]) >= 2, r[1], len(r[2])))
        systems = []
        for row_y, row_len, ends in sorted(rows):
            if len(ends) == 1 and not any(
                re.search(r"[0-7]", w[4])
                and abs((w[1] + w[3]) / 2 - row_y) < row_len * 0.45
                and w[2] < ends[-1]
                for w in words
            ):
                continue
            if not 0.85 * length <= row_len <= 1.15 * length:
                continue
            if systems and abs(systems[-1][0] - row_y) < length * 0.55:
                if len(ends) > len(systems[-1][1]):
                    systems[-1] = (row_y, ends)
            else:
                systems.append((row_y, ends))
        if sum(len(ends) for _, ends in systems) != measures:
            raise ValueError(
                "简谱转调附近的小节线与识读结果不一致，请按转调位置分段上传。"
            )
        ordinal = sum(
            len(ends) for row_y, ends in systems if row_y < cy - length * 0.55
        )
        ordinal += sum(end < x - length * 0.12 for end in bars)
        if ordinal >= measures or ordinal in changes and changes[ordinal] != key:
            raise ValueError("简谱转调的位置有歧义，请核对原图后分段上传。")
        changes[ordinal] = key
    if 0 not in changes:
        changes[0] = inherited
    if manual:
        changes[0] = manual
    return dict(sorted(changes.items()))


def correct_pitches(root, changes):
    """按原谱调号换算音高。_Recalculate pitches in the printed key.
    保留识别出的音级、变音记号和八度点。_Keep the detected degrees, accidentals and octave dots.
    """
    for part in root.findall("part"):
        old_fifths = 0
        for idx, measure in enumerate(part.findall("measure")):
            old = measure.findtext("attributes/key/fifths")
            if old is not None:
                old_fifths = int(old)
            if idx in changes:
                target, mode = from_name(changes[idx])
            for note in measure.findall("note"):
                pitch = note.find("pitch")
                if pitch is None:
                    continue
                token = printable(get_pitch(note), "123", old_fifths, {}, {})
                (step, alter, octave), _ = decode_pitch(
                    JP_PITCH.fullmatch(token), "123", target, {}, {}
                )
                pitch.find("step").text = step
                pitch.find("octave").text = str(octave)
                alt = pitch.find("alter")
                if alter and alt is None:
                    alt = ET.Element("alter")
                    pitch.insert(1, alt)
                if alter:
                    alt.text = str(alter)
                elif alt is not None:
                    pitch.remove(alt)
                accidental = note.find("accidental")
                if accidental is not None and old_fifths != target:
                    note.remove(accidental)
            if old is not None or idx in changes:
                set_key(attrs_of(measure), target, mode)
