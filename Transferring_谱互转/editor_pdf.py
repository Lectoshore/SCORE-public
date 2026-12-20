"""后台将已校验的五线谱编辑页从 SVG 转为矢量 PDF。_The worker renders verified staff editor SVGs as a vector PDF."""

import ctypes as C
from contextlib import ExitStack
import xml.etree.ElementTree as ET


class Rectangle(C.Structure):
    _fields_ = [(name, C.c_double) for name in ("x", "y", "width", "height")]


def editor_pdf(folder, count, destination):
    svg, cairo, gobject = (
        C.CDLL(lib)
        for lib in ("librsvg-2.so.2", "libcairo.so.2", "libgobject-2.0.so.0")
    )
    ptr, number = C.c_void_p, C.c_double

    def bind(lib, name, result, *args):
        function = getattr(lib, name)
        function.restype, function.argtypes = result, args
        return function

    load = bind(svg, "rsvg_handle_new_from_data", ptr, C.c_char_p, C.c_size_t, ptr)
    render = bind(
        svg, "rsvg_handle_render_document", C.c_int, ptr, ptr, C.POINTER(Rectangle), ptr
    )
    unref = bind(gobject, "g_object_unref", None, ptr)
    create = bind(cairo, "cairo_pdf_surface_create", ptr, C.c_char_p, number, number)
    resize = bind(cairo, "cairo_pdf_surface_set_size", None, ptr, number, number)
    context = bind(cairo, "cairo_create", ptr, ptr)
    release = bind(cairo, "cairo_destroy", None, ptr)
    surface_release = bind(cairo, "cairo_surface_destroy", None, ptr)
    next_page = bind(cairo, "cairo_show_page", None, ptr)
    finish = bind(cairo, "cairo_surface_finish", None, ptr)
    status = bind(cairo, "cairo_surface_status", C.c_int, ptr)
    with ExitStack() as clean:
        surface = create(bytes(destination), 595, 842)
        clean.callback(surface_release, surface)
        ctx = context(surface)
        clean.callback(release, ctx)
        for page in range(1, count + 1):
            data = (folder / f"page-{page}.svg").read_bytes()
            box = list(map(float, ET.fromstring(data).get("viewBox").split()))
            if len(box) != 4 or not all(0 < v <= 100000 for v in box[2:]):
                raise ValueError("编辑器谱页尺寸无效。")
            paper = Rectangle(0, 0, 595, 595 * box[3] / box[2])
            resize(surface, paper.width, paper.height)
            handle = load(data, len(data), None)
            if not handle:
                raise ValueError("无法打开编辑器谱页。")
            try:
                if not render(handle, ctx, C.byref(paper), None):
                    raise ValueError("编辑器谱页无法导出。")
            finally:
                unref(handle)
            next_page(ctx)
        finish(surface)
        if status(surface):
            raise ValueError("编辑器 PDF 写入异常。")
