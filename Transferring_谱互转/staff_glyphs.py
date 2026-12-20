"""以图像坐标读取矢量 PDF 中明示的 SMuFL 符号。_Read encoded SMuFL glyphs in vector PDFs in image coordinates."""

import ctypes as C
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def pdfium():
    lib = C.CDLL(str(Path(__file__).resolve().parent / "tools/dolce/libpdfium.so"))
    ptr, integer, num = C.c_void_p, C.c_int, C.c_double
    for name, ret, params in (
        ("FPDF_InitLibrary", None, ()),
        ("FPDF_LoadDocument", ptr, (C.c_char_p, C.c_char_p)),
        ("FPDF_LoadPage", ptr, (ptr, integer)),
        ("FPDFText_LoadPage", ptr, (ptr,)),
        ("FPDFText_CountChars", integer, (ptr,)),
        ("FPDFText_GetUnicode", C.c_uint, (ptr, integer)),
        (
            "FPDFText_GetCharOrigin",
            integer,
            (ptr, integer, C.POINTER(num), C.POINTER(num)),
        ),
        (
            "FPDF_PageToDevice",
            integer,
            (
                ptr,
                integer,
                integer,
                integer,
                integer,
                integer,
                num,
                num,
                C.POINTER(integer),
                C.POINTER(integer),
            ),
        ),
        ("FPDFText_GetCharBox", integer, (ptr, integer, *([C.POINTER(num)] * 4))),
        ("FPDFText_ClosePage", None, (ptr,)),
        ("FPDF_ClosePage", None, (ptr,)),
        ("FPDF_CloseDocument", None, (ptr,)),
    ):
        func = getattr(lib, name)
        func.restype = ret
        func.argtypes = list(params)
    lib.FPDF_InitLibrary()
    return lib


def printed_symbols(path, page_number, size, widths=None):
    lib = pdfium()
    doc = lib.FPDF_LoadDocument(bytes(path), None)
    if not doc:
        return []
    page = text = None
    result = []
    try:
        page = lib.FPDF_LoadPage(doc, page_number - 1)
        if not page:
            return []
        text = lib.FPDFText_LoadPage(page)
        if not text:
            return []
        count = lib.FPDFText_CountChars(text)
        if count > 100000:
            return []
        for i in range(count):
            code = lib.FPDFText_GetUnicode(text, i)
            if not (0xE000 <= code <= 0xF8FF or code in (51, 53, 55)):
                continue
            x, y = C.c_double(), C.c_double()
            if not lib.FPDFText_GetCharOrigin(text, i, C.byref(x), C.byref(y)):
                continue
            ix, iy = C.c_int(), C.c_int()
            if lib.FPDF_PageToDevice(
                page, 0, 0, *size, 0, x.value, y.value, C.byref(ix), C.byref(iy)
            ):
                result.append((code, ix.value, iy.value))
                if widths is not None and code in (0xE0A2, 0xE0A3, 0xE0A4):
                    left, right, bottom, top = [C.c_double() for _ in range(4)]
                    if lib.FPDFText_GetCharBox(
                        text, i, *map(C.byref, (left, right, bottom, top))
                    ):
                        widths[ix.value, iy.value] = right.value - left.value
    finally:
        if text:
            lib.FPDFText_ClosePage(text)
        if page:
            lib.FPDF_ClosePage(page)
        lib.FPDF_CloseDocument(doc)
    return result


def complete_symbols(source, pg, size, work, widths=None):
    import subprocess
    import xml.etree.ElementTree as ET
    from collections import defaultdict

    raw = printed_symbols(source, pg, size, widths)
    if not any(0xE0A0 <= v <= 0xE0AF for v, x, y in raw):
        return raw
    svg = work / f"staff-symbols-{pg}.svg"
    out = subprocess.run(
        ["pdftocairo", "-f", str(pg), "-l", str(pg), "-svg", source, svg],
        capture_output=True,
        timeout=35,
    )
    if out.returncode or not svg.exists() or svg.stat().st_size > 20_000_000:
        return raw
    root = ET.parse(svg).getroot()
    _, _, w, h = map(float, root.get("viewBox").split())
    bins = defaultdict(list)
    for v, x, y in raw:
        bins[x // 4, y // 4].append((v, x, y))
    maps = defaultdict(set)
    symbols = []
    for use in root.findall(".//{*}use"):
        href = use.get("{http://www.w3.org/1999/xlink}href", "")
        if not href.startswith("#glyph") or not use.get("x") or not use.get("y"):
            continue
        x, y = (
            round(float(use.get("x")) * size[0] / w),
            round(float(use.get("y")) * size[1] / h),
        )
        possible = [
            (abs(px - x) + abs(py - y), v)
            for i in range(x // 4 - 1, x // 4 + 2)
            for j in range(y // 4 - 1, y // 4 + 2)
            for v, px, py in bins[i, j]
            if abs(x - px) <= 2 and abs(y - py) <= 2
        ]
        if possible:
            maps[href].add(min(possible)[1])
        symbols.append((href, x, y))
    expanded = [
        (next(iter(maps[href])), x, y) for href, x, y in symbols if len(maps[href]) == 1
    ]
    return expanded if len(expanded) >= len(raw) * 0.90 else raw
