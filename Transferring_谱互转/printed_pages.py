"""仅当原始 JPEG 像素能重现整页 PDF 时才提取。_Extract JPEG pixels only if they match the full PDF rendering."""

import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image


def render_pdf_page(source, number, edge, prefix):
    subprocess.run(
        [
            "pdftoppm",
            "-f",
            str(number),
            "-l",
            str(number),
            "-singlefile",
            "-scale-to",
            str(edge),
            "-gray",
            "-png",
            source,
            prefix,
        ],
        check=True,
        capture_output=True,
        timeout=40,
    )
    return Path(str(prefix) + ".png")


def jpeg_page(jpeg, dims, box, channels, destination):
    """将原始 JPEG 码流嵌入原尺寸的空白页。_Embed the unchanged JPEG stream in a blank page of the same size."""
    w, h = dims
    pw, ph = box
    contents = f"q {pw:.6f} 0 0 {ph:.6f} 0 0 cm /I Do Q".encode()
    colour = b"DeviceGray" if channels == 1 else b"DeviceRGB"
    image_dict = (
        b"<</Type/XObject/Subtype/Image/Width %d/Height %d/ColorSpace/%s/BitsPerComponent 8/Filter/DCTDecode/Length %d>>"
        % (w, h, colour, len(jpeg))
    )
    objects = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 %f %f]/Resources<</XObject<</I 4 0 R>>>>/Contents 5 0 R>>"
        % (pw, ph),
        image_dict + b"\nstream\n" + jpeg + b"\nendstream",
        b"<</Length %d>>\nstream\n" % len(contents) + contents + b"\nendstream",
    ]
    with destination.open("wb") as stream:
        stream.write(b"%PDF-1.4\n")
        offsets = []
        for index, obj in enumerate(objects, 1):
            offsets.append(stream.tell())
            stream.write(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
        xref = stream.tell()
        stream.write(b"xref\n0 6\n0000000000 65535 f \n")
        for offset in offsets:
            stream.write(f"{offset:010d} 00000 n \n".encode())
        stream.write(
            f"trailer\n<</Size 6/Root 1 0 R>>\nstartxref\n{xref}\n%%EOF\n".encode()
        )


def native_scan_pages(source, count, work):
    rows = subprocess.check_output(
        ["pdfimages", "-list", source], text=True, stderr=subprocess.DEVNULL, timeout=20
    ).splitlines()[2:]
    if len(rows) != count:
        return None
    specs = []
    for number, line in enumerate(rows, 1):
        fields = line.split()
        if (
            len(fields) < 10
            or fields[0] != str(number)
            or fields[2] != "image"
            or fields[5] not in {"gray", "rgb"}
            or fields[7:9] != ["8", "jpeg"]
        ):
            return None
        dims = tuple(map(int, fields[3:5]))
        if not 1400 <= max(dims) <= 4200 or min(dims) < 800:
            return None
        specs.append((dims, int(fields[6])))
    boxes = subprocess.check_output(
        ["pdfinfo", "-f", "1", "-l", str(count), "-box", source],
        text=True,
        stderr=subprocess.DEVNULL,
        timeout=20,
    )
    sizes = re.findall(r"^Page\s+\d+ size:\s+([\d.]+) x ([\d.]+) pts", boxes, re.M)
    if len(sizes) != count:
        return None
    temp = work / "native-jpeg"
    temp.mkdir(exist_ok=True)
    subprocess.run(
        ["pdfimages", "-j", source, temp / "image"],
        check=True,
        capture_output=True,
        timeout=45,
    )
    files = sorted(temp.glob("image-*.jpg"))
    if len(files) != count:
        return None
    pages = []
    for number, (file, (dims, channels), size) in enumerate(
        zip(files, specs, sizes), 1
    ):
        with Image.open(file) as image:
            if image.size != dims or image.format != "JPEG":
                return None
        box = tuple(map(float, size))
        if abs(box[0] / box[1] - dims[0] / dims[1]) > 0.001:
            return None
        wrapper = temp / "plain.pdf"
        jpeg_page(file.read_bytes(), dims, box, channels, wrapper)
        edge = max(dims)
        full = render_pdf_page(source, number, edge, temp / "full")
        plain = render_pdf_page(wrapper, 1, edge, temp / "plain")
        with Image.open(full) as a, Image.open(plain) as b:
            if max(abs(a.width-b.width), abs(a.height-b.height)) > 1:
                return None
            # Poppler 向上取整时可能多出一行或一列像素。_Poppler may round a page edge up by one pixel.
            # 多出的边缘须全白，重叠像素须完全相同。_Require a white extra edge and identical overlap pixels.
            width, height = min(a.width,b.width), min(a.height,b.height)
            left, right = np.asarray(a), np.asarray(b)
            if (not np.array_equal(left[:height,:width],right[:height,:width])
                    or any(np.any(edge!=255) for frame in (left,right) for edge in (frame[height:],frame[:,width:]))):
                return None
        pages.append(file)
    return pages
