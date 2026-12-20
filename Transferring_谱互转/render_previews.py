"""用 MuseScore Studio 渲染低音段落的前后两版。_Render both versions of the bass passage in MuseScore Studio."""

import subprocess
import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from native_trial import ROOT
from masters import schema_check
from render_views import musescore_batch


def bass_excerpt(source, path):
    tree = ET.parse(source)
    root = tree.getroot()
    parts = root.findall("part")
    bass = next(
        sp
        for sp in root.findall("part-list/score-part")
        if "Electric Bass" in sp.findtext("part-name", "")
    )
    ident = bass.get("id")
    for sp in root.findall("part-list/score-part"):
        if sp.get("id") != ident:
            root.find("part-list").remove(sp)
    for part in parts:
        if part.get("id") != ident:
            root.remove(part)
        else:
            for m in part.findall("measure")[4:]:
                part.remove(m)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)
    schema_check(path)


def render():
    out = ROOT / "display/首04_对照"
    out.mkdir(parents=True, exist_ok=True)
    src = ROOT / "masters/SCORES/首04/score.musicxml"
    fixed = ROOT / "display/SCORES/首04/staff.musicxml"
    jobs = []
    for label, p in (("before", src), ("after", fixed)):
        part = out / (label + ".musicxml")
        bass_excerpt(p, part)
        jobs.append({"in": str(part), "out": str(out / (label + ".pdf"))})
    jobs.append({"in": str(fixed), "out": str(out / "full-score.pdf")})
    jobs.append({"in": str(out / "after.musicxml"), "out": str(out / "after.mscx")})
    musescore_batch(jobs, out / "musescore.log")
    for label in ("before", "after"):
        # 两版都从第一张 A4 页面裁出同一谱行。_Crop the same system from the first A4 page in both versions.
        subprocess.run(
            [
                "pdftoppm",
                "-f",
                "1",
                "-l",
                "1",
                "-r",
                "135",
                "-x",
                "95",
                "-y",
                "214",
                "-W",
                "1000",
                "-H",
                "119",
                "-png",
                "-singlefile",
                out / (label + ".pdf"),
                out / label,
            ],
            check=True,
        )
    merged = ET.parse(out / "after.mscx")
    bass_pitches = [
        int(n.text)
        for n in merged.findall("./Score/Staff/Measure/voice/Chord/Note/pitch")
    ]
    if bass_pitches != [36] * 8:
        raise ValueError(
            f"MuseScore did not recover eight sounding C2 attacks: {bass_pitches}"
        )
    print(f"MuseScore read {len(bass_pitches)} C2 attacks in the four-bar excerpt")
    render_short_rests(out)


def melody_excerpt(source, path):
    tree = ET.parse(source)
    root = tree.getroot()
    parts = root.findall("part")
    root.remove(parts[2])
    definitions = root.find("part-list")
    definitions.remove(definitions.find(f"score-part[@id='{parts[2].get('id')}']"))
    for part in parts[:2]:
        bars = part.findall("measure")
        excerpt = part.find("measure[@number='18']")
        attrs = deepcopy(bars[0].find("attributes"))
        assert not any(b.find("attributes") is not None for b in bars[1:18])
        part[:] = [excerpt]
        excerpt.insert(0, attrs)
    tree.write(path, encoding="utf-8", xml_declaration=True)
    schema_check(path)


def crop_system(pdf, png):
    import re

    command = ["pdftoppm", "-f", "1", "-l", "1", "-r", "135", "-singlefile"]
    raster = subprocess.check_output([*command, "-gray", pdf])
    header = re.match(rb"P5\s+(\d+)\s+(\d+)\s+255\s", raster)
    width, height = map(int, header.groups())
    pixels = raster[header.end() :]
    ink = [i for i, c in enumerate(pixels[: width * (height // 2)]) if c < 110]
    left = max(0, min(i % width for i in ink) - 18)
    right = min(width, max(i % width for i in ink) + 19)
    top = max(0, ink[0] // width - 15)
    bottom = min(height, ink[-1] // width + 16)
    subprocess.run(
        [
            *command,
            "-x",
            str(left),
            "-y",
            str(top),
            "-W",
            str(right - left),
            "-H",
            str(bottom - top),
            "-png",
            pdf,
            png.with_suffix(""),
        ],
        check=True,
    )


def render_short_rests(out):
    before = ROOT / "baseline/首04_未应用展示规则/首轮展示.staff.musicxml"
    after = ROOT / "display/SCORES/首04/staff.musicxml"
    with TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        pairs = []
        for name, source in (("rest32-before", before), ("rest32-after", after)):
            excerpt = out / (name + ".musicxml")
            melody_excerpt(source, excerpt)
            pairs.append((excerpt, work / (name + ".pdf")))
        for source in sorted((ROOT / "display/SCORES").glob("*/staff.musicxml")):
            pairs.append((source, work / (source.parent.name + ".pdf")))
        musescore_batch(
            [{"in": str(src), "out": str(pdf)} for src, pdf in pairs],
            out / "rest32-render.log",
        )
        counts = {}
        for src, pdf in pairs:
            glyphs = (
                subprocess.check_output(["pdftotext", "-raw", pdf, "-"])
                .decode()
                .count("\ue4e8")
            )
            assert glyphs == (2 if pdf.stem == "rest32-before" else 0), (
                pdf.name,
                glyphs,
            )
            counts[pdf.stem] = glyphs
        for src, pdf in pairs:
            if pdf.stem.startswith("rest32-"):
                crop_system(pdf, out / (pdf.stem + ".png"))
            pdf.replace(src.with_suffix(".pdf"))
    (out / "rest32-pdf-counts.json").write_text(
        json.dumps(counts, ensure_ascii=False, indent=1) + "\n"
    )


if __name__ == "__main__":
    render()
