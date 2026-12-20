"""从展示谱渲染前端资源。_Render frontend assets from display scores.
始终保持后端母谱只读。_Keep the backend master read-only.
"""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from native_trial import ROOT, dolce_command


def musescore_batch(jobs, log, *, runtime=None, style=None):
    app = ROOT.parent / ".conda/tools/musescore-4.6.5"
    state = runtime if runtime is not None else app / "state"
    if runtime is not None:
        (state / "runtime").mkdir(mode=0o700, parents=True, exist_ok=True)
    env = {
        **os.environ,
        "PATH": str(app / "x11/usr/bin") + os.pathsep + os.environ["PATH"],
        "LD_LIBRARY_PATH": str(app / "x11/usr/lib/x86_64-linux-gnu"),
        "XDG_CONFIG_HOME": str(state / "config"),
        "XDG_DATA_HOME": str(state / "data"),
        "XDG_CACHE_HOME": str(state / "cache"),
        "XDG_RUNTIME_DIR": str(state / "runtime"),
        "TMPDIR": str(state),
    }
    with TemporaryDirectory(dir=log.parent) as tmp:
        plan = Path(tmp) / "jobs.json"
        plan.write_text(json.dumps(jobs, ensure_ascii=False))
        with log.open("w") as stream:
            subprocess.run(
                [
                    app / "x11/usr/bin/xvfb-run",
                    "-a",
                    app / "squashfs-root/AppRun",
                    *(["-S", str(style)] if style else []),
                    "-j",
                    plan,
                ],
                env=env,
                stdout=stream,
                stderr=stream,
                check=True,
                timeout=180,
            )


def outline_music_symbols(root, svg):
    """让简谱在没有乐谱字体的设备上显示变音记号。_Render accidentals on devices without music fonts."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.ttLib import TTFont

    # 只读 Dolce 生成的单个音乐符号，保留曲名、歌词和谱面数字。_Keep titles, lyrics and digits as text.
    symbols = [
        node
        for node in root.iter(svg + "text")
        if node.get("font-family") == "Bravura"
        and len(node) == 0
        and re.fullmatch(r"[\ue000-\uf8ff]", node.text or "")
    ]
    if not symbols:
        return
    outlines = {}
    with TTFont(ROOT / "tools/dolce/Bravura.otf") as font:
        cmap = font.getBestCmap()
        glyphs = font.getGlyphSet()
        for node in symbols:
            code = ord(node.text)
            if code not in cmap:
                raise ValueError(f"乐谱字体缺少符号_Missing music glyph U+{code:04X}")
            if code not in outlines:
                pen = SVGPathPen(glyphs)
                glyphs[cmap[code]].draw(pen)
                outlines[code] = pen.getCommands()
            # 字体纵轴向上，SVG 纵轴向下。_Flip the vertical axis about the original text baseline.
            scale = float(node.attrib.pop("font-size")) / font["head"].unitsPerEm
            x, y = node.attrib.pop("x", "0"), node.attrib.pop("y", "0")
            original = node.get("transform", "")
            node.tag, node.text = svg + "path", None
            del node.attrib["font-family"]
            node.set("d", outlines[code])
            node.set("data-smufl", f"{code:04X}")
            node.set("transform", f"{original} translate({x} {y}) scale({scale} {-scale})".strip())


def numbered_svg(source, output):
    svg = "{http://www.w3.org/2000/svg}"
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    with TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        render_source = source
        # 原始 ABC 只有曲目编号，没有标题。_The source ABC files have catalogue numbers but no titles.
        if re.fullmatch(r"首\d+", source.parent.name):
            original = source.read_text()
            if "T:Untitled" in original.splitlines():
                render_source = work / "labelled.123"
                render_source.write_text(
                    original.replace(
                        "\nT:Untitled\n", "\nT:" + source.parent.name + "\n", 1
                    )
                )
        with (output.parent / "numbered-render.log").open("w") as records:
            subprocess.run(
                dolce_command(render_source, work / "raw.svg", ["--view=jianpu", "--paper=long"]),
                stdout=records,
                stderr=records,
                check=True,
                timeout=120,
            )
        tree = ET.parse(work / "raw.svg")
        root = tree.getroot()
        x, y, width, height = map(float, root.get("viewBox").split())
        # Dolce 平移页面后，长声部名可能伸到 x=0 左侧。_Dolce can shift long voice labels left of x=0.
        # 扩展视口，让浏览器显示完整名称。_Expand the viewport so the browser shows each label in full.
        left = x
        for group in root.findall(svg + "g"):
            m = re.fullmatch(
                r"matrix\(1 0 0 1 ([-.\d]+) ([-.\d]+)\)", group.get("transform", "")
            )
            if m and float(m[1]) < left:
                left = float(m[1]) - 8
        width += x - left
        root.set("viewBox", f"{left:g} {y:g} {width:.4f} {height:.4f}")
        root.set("width", f"{width:.4f}")
        background = ET.Element(
            svg + "rect",
            x=str(left),
            y=str(y),
            width=str(width),
            height=str(height),
            fill="white",
        )
        root.insert(0, background)
        outline_music_symbols(root, svg)
        candidate = work / "view.svg"
        tree.write(candidate, encoding="utf-8", xml_declaration=True)
        candidate.replace(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "directory", type=Path, help="包含 staff.musicxml 和 numbered.123 的展示目录"
    )
    args = p.parse_args()
    d = args.directory.resolve()
    with TemporaryDirectory(dir=d) as tmp:
        pdf = Path(tmp) / "staff.pdf"
        musescore_batch(
            [{"in": str(d / "staff.musicxml"), "out": str(pdf)}], d / "staff-render.log"
        )
        subprocess.run(["pdfinfo", pdf], capture_output=True, check=True)
        pdf.replace(d / "staff.pdf")
    numbered_svg(d / "numbered.123", d / "numbered.svg")
    print(d / "staff.pdf", d / "numbered.svg", sep="\n")
