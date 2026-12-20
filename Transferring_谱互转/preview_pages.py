"""将印刷谱转成图像，只索引含谱表的页面。_Rasterize the printed score and index only pages with a staff system."""

import re
import shutil
import subprocess

from PIL import Image, ImageOps


def has_short_staff(mask):
    # 末行宽度可能不足页宽的一成。_The last system can span less than a tenth of the page width.
    # 要求五条横线对齐且等距，排除标题。_Require five aligned, evenly spaced lines to exclude titles.
    width, height = mask.size
    pixels = mask.tobytes()
    runs = {}
    pattern = re.compile(b"\xff{32,}")
    for y in range(height):
        spans = [
            m.span() for m in pattern.finditer(pixels[y * width : (y + 1) * width])
        ]
        if spans:
            runs[y] = spans
    for y, spans in runs.items():
        for start, stop in spans:
            x = (start + stop) // 2
            for step in range(3, 21):
                if all(
                    any(
                        a <= x <= b
                        for dy in (-1, 0, 1)
                        for a, b in runs.get(y + n * step + dy, ())
                    )
                    for n in range(1, 5)
                ):
                    return True
    return False


def rasterize(pdf, pages, runtime, first):
    pages.mkdir(exist_ok=True)
    info = subprocess.check_output(["pdfinfo", pdf], timeout=15).decode()
    total = int(re.search(r"^Pages:\s+(\d+)", info, re.M)[1])
    if not 1 <= total <= 320:
        raise ValueError("五线谱页数超出预览范围。")
    prefix = runtime / "staff-raster"
    subprocess.run(
        ["pdftoppm", "-scale-to", "1550", "-gray", "-png", pdf, prefix],
        check=True,
        timeout=100,
    )
    files = sorted(
        runtime.glob("staff-raster-*.png"), key=lambda p: int(p.stem.rsplit("-", 1)[1])
    )
    if len(files) != total:
        raise ValueError("五线谱分页渲染不完整。")
    visible = []
    for i, png in enumerate(files, 1):
        with Image.open(png) as im:
            gray = im.convert("L")
            mask = gray.point(lambda x: 255 if x < 185 else 0)
            # 仅有页码也会留下墨迹。_Even a page number leaves ink.
            # 须有多条达到谱线长度的横线。_Require several horizontal lines as long as staff lines.
            histogram = mask.resize((1, mask.height), Image.Resampling.BOX)
            if sum(
                v > 28 for v in histogram.get_flattened_data()
            ) >= 5 or has_short_staff(mask):
                box = mask.getbbox()
                crop = gray.crop(box)
                ImageOps.expand(crop, border=22, fill=255).save(
                    pages / f"{len(visible) + 1}.png"
                )
                visible.append(i)
        png.unlink()
    if not visible:
        raise ValueError("五线谱中未检测到可展示的谱表。")
    shutil.copyfile(pages / "1.png", first)
    return total, visible


def discard_empty_generated_pages(pdf, runtime, visible):
    # 保留未裁剪的渲染结果和上传原件。_Preserve the uncropped rendering and the original upload.
    pieces = runtime / "pdf-pages"
    pieces.mkdir(exist_ok=True)
    subprocess.run(["pdfseparate", pdf, str(pieces / "%d.pdf")], check=True, timeout=35)
    assembled = pieces / "score.pdf"
    subprocess.run(
        ["pdfunite", *[pieces / f"{i}.pdf" for i in visible], assembled],
        check=True,
        timeout=35,
    )
    subprocess.run(
        ["pdfinfo", assembled], stdout=subprocess.DEVNULL, check=True, timeout=15
    )
    pdf.replace(runtime / "untrimmed.pdf")
    assembled.replace(pdf)
