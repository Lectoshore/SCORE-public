"""采用指定出版谱前逐页按原分辨率比对。_Check each page at full resolution before using a pinned edition."""

from copy import deepcopy
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from printed_pages import render_pdf_page
from tonality import attrs_of

LIBRARY = Path(__file__).resolve().parents[1] / "临时他人测试存放/示例/公开出版谱"
ATTR_ORDER = (
    "footnote",
    "level",
    "divisions",
    "key",
    "time",
    "staves",
    "part-symbol",
    "instruments",
    "clef",
    "staff-details",
    "transpose",
    "for-part",
    "directive",
    "measure-style",
)
INHERITED = {
    "divisions",
    "key",
    "time",
    "staves",
    "part-symbol",
    "instruments",
    "clef",
    "staff-details",
    "transpose",
    "for-part",
}


def excerpt(score, first, last):
    root = ET.parse(score).getroot()
    for part in root.findall("part"):
        bars = part.findall("measure")
        current = {}
        for bar in bars[:first]:
            for attrs in bar.findall("attributes"):
                for value in attrs:
                    if value.tag in INHERITED:
                        current[value.tag, value.get("number", "1")] = value
        if current:
            initial = attrs_of(bars[first])
            for value in initial:
                current.pop((value.tag, value.get("number", "1")), None)
            initial.extend(deepcopy(value) for value in current.values())
            initial[:] = sorted(initial, key=lambda value: ATTR_ORDER.index(value.tag))
        for bar in bars[:first] + bars[last:]:
            part.remove(bar)
    from optical_input import explicit_voice_gaps

    explicit_voice_gaps(root)
    return root


def thumbnail(path):
    with Image.open(path) as page:
        return np.asarray(
            page.convert("L").resize((120, 160), Image.Resampling.BOX), dtype=np.float32
        )


def page_pixels(source, number, native, work):
    if source.suffix.lower() == ".pdf":
        file = (
            native[number - 1]
            if native
            else render_pdf_page(source, number, 3500, work / "compare-upload")
        )
        with Image.open(file) as img:
            return img.convert("L")
    with Image.open(source) as image:
        image.seek(number - 1)
        image = ImageOps.exif_transpose(image)
        if min(image.size) < 800 or not 1400 <= max(image.size) <= 4200:
            return None
        if "A" in image.getbands() or "transparency" in image.info:
            rgba = image.convert("RGBA")
            white = Image.new("L", image.size, 255)
            white.paste(rgba.convert("L"), mask=rgba.getchannel("A"))
            return white
        return image.convert("L")


def compare_edition(source, pages, native, work):
    if not (LIBRARY / "current").is_file():
        return None
    version = (LIBRARY / "current").read_text().strip()
    if not re.fullmatch(r"[0-9a-f]{20}", version):
        return None
    release = LIBRARY / version
    entries = json.loads((release / "manifest.json").read_text())
    small = [thumbnail(p) for p in pages]
    candidates = []
    for entry in entries:
        folder = release / entry["id"]
        thumbs = [thumbnail(folder / name) for name in entry["thumbnails"]]
        for start in range(len(thumbs) - len(small) + 1):
            if all(np.mean((a - b) ** 2) < 1800 for a, b in zip(small, thumbs[start:])):
                candidates.append((entry, folder, start))
    matches = []
    for entry, folder, start in candidates:
        errors = []
        for number in range(1, len(pages) + 1):
            given = page_pixels(source, number, native, work)
            if given is None:
                break
            raster = render_pdf_page(
                folder / "score.pdf",
                start + number,
                max(given.size),
                work / "compare-reference",
            )
            with Image.open(raster) as ref:
                if given.size != ref.size:
                    break
                error = np.abs(
                    np.asarray(given, dtype=np.int16)
                    - np.asarray(ref.convert("L"), dtype=np.int16)
                )
                peak = int(error.max())
                rms = float(np.sqrt(np.mean(np.square(error, dtype=np.float32))))
            # 附点或变音记号的变化对整页均值影响很小。_A dot or accidental barely affects the page average.
            # 逐像素限制误差，才能发现这类差异。_Check the peak pixel error to catch these changes.
            if peak > 32 or rms > 1.8:
                break
            errors.append({"max": peak, "rms": round(rms, 4)})
        if len(errors) == len(pages):
            cuts = entry["pageCuts"]
            first, end = cuts[start], cuts[start + len(pages)]
            matches.append(
                (
                    excerpt(folder / "score.musicxml", first, end),
                    {
                        "title": entry["title"],
                        "url": entry["url"],
                        "firstPage": start + 1,
                        "lastPage": start + len(pages),
                        "firstMeasureIndex": first + 1,
                        "lastMeasureIndex": end,
                        "sourceSha256": entry["sourceSha256"],
                        "pageErrors": errors,
                    },
                )
            )
    return matches[0] if len(matches) == 1 else None
