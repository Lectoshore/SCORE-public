"""离线沙箱内只处理一个任务。导出以母谱为准，各种预览按需降级。"""

import json
import os
import re
import sys
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

from settings import BUILD, EXPERIMENT, FORMATS, PREVIEWS

sys.path.insert(0, str(EXPERIMENT))
from convert_score import convert
from display_score import derive
from midi_input import MIDI_SUFFIXES, import_midi
from optical_input import SUFFIXES as OPTICAL_SUFFIXES
from optical_input import import_optical
from preview_pages import discard_empty_generated_pages, rasterize
from render_views import musescore_batch, numbered_svg
from score_edit import apply_edit, build_editor
from tonality import GENERATED, resolve
from verify_display import performance, sounding_tracks

# 原生 bubblewrap 只挂载 /job；离线容器由调度进程设置独立的中转目录。
WORK = Path(os.environ.get("SCORES_JOB_DIR", "/job"))
OUTPUT = WORK / "输出"
RUN = WORK / "运行"


def record(path, value):
    # 服务端可在任务执行期间轮询。写完再替换，防止读到截断的 JSON。
    stage = path.with_suffix(".tmp")
    stage.write_text(json.dumps(value, ensure_ascii=False))
    stage.replace(path)


def progress(message):
    record(RUN / "progress.json", {"step": message})


def xml_input(path):
    """检查上传或转换得到的 MusicXML，阻止实体与外部资源进入排版器。"""
    raw = path.read_bytes()
    if len(raw) > 48 * 1024 * 1024:
        raise ValueError("解包后的乐谱过大。")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("请将乐谱保存为 UTF-8 编码。") from None
    if "<!ENTITY" in text or "\0" in text:
        raise ValueError("谱面包含无法导入的 XML 声明。")
    # 兼容标准 MusicXML 的外部 DTD 声明，解析前移除，避免联网加载。
    if "<!DOCTYPE" in text:
        simple = r'<!DOCTYPE\s+score-partwise\s+(?:PUBLIC\s+["\'][^"\'<>\[\]]*["\']\s+)?(?:SYSTEM\s+)?["\'][^"\'<>\[\]]*["\']\s*>'
        text, removed = re.subn(simple, "", text, count=1)
        if not removed or "<!DOCTYPE" in text:
            raise ValueError("请导出标准的独立 MusicXML 谱。")
        path = RUN / "input-clean.musicxml"
        path.write_text(text)
    root = ET.fromstring(text)
    if root.tag != "score-partwise":
        raise ValueError("请上传按声部分组的 MusicXML（score-partwise）。")
    if len(root.findall("part")) > 64 or sum(1 for _ in root.iter("note")) > 35000:
        raise ValueError("这份乐谱超出单次 64 声部或 35,000 音符的限制，请按乐章拆分。")
    for node in root.iter():
        if node.tag in {"image", "credit-image", "opus"} or any(
            name.rsplit("}", 1)[-1] in {"href", "source"} for name in node.attrib
        ):
            raise ValueError("这份谱引用了外部资源，请导出内含记谱内容的独立文件。")
    return path


def readable_error(exc):
    # 完整异常留在任务日志，返回前端的错误尽量不携带路径或底层工具输出。
    message = str(exc).strip()
    if isinstance(exc, ET.ParseError):
        return "MusicXML 结构有误，请检查原文件是否完整。"
    if (
        isinstance(exc, ValueError)
        and re.search(r"[\u4e00-\u9fff]", message)
        and not any(
            marker in message
            for marker in (str(WORK), str(EXPERIMENT), "Schemas validity")
        )
    ):
        return message[:240]
    if "supplement" in message or "notation edition" in message:
        return "记谱补充数据与正文不匹配，请上传同一版文件。"
    if "validity error" in message or "fails to validate" in message:
        return "谱面未通过 MusicXML 结构校验，请检查字段与顺序。"
    if "transposition" in message or "source key" in message:
        return "请在母谱中明确标记调号和移调音程。"
    return (
        "当前转换器无法可靠读取这份谱的记法。请检查文件，或导出 MusicXML 4.0 后重试。"
    )


def build_master(request):
    """将任意入口统一成母谱，并保留识谱、MIDI 和调性诊断。"""
    source = WORK / "输入" / ("source" + request["suffix"])
    companion = source.parent / "notation.json"
    progress("读取原谱")
    # 编辑和换格式传入的是上版母谱，仍需携带首次识谱的原页信息。
    optical = request.get("optical")
    optical_input = source.suffix in OPTICAL_SUFFIXES
    if optical_input:
        recognized = RUN / "recognized.musicxml"
        optical = import_optical(
            source,
            recognized,
            kind=request.get("sourceKind", "auto"),
            key=request.get("key", "auto"),
            compare_edition=request.get("compareEdition", False),
            progress=progress,
        )
        source = xml_input(recognized)
    elif source.suffix in {".xml", ".musicxml"}:
        source = xml_input(source)
    elif source.suffix not in MIDI_SUFFIXES:
        text = source.read_text(encoding="utf-8-sig")
        if "abc-include" in text.lower():
            raise ValueError("请将引用内容合并为独立谱文件后再上传。")
        if source.read_bytes().startswith(b"\xef\xbb\xbf"):
            source = RUN / ("input" + source.suffix)
            source.write_text(text)
    master = RUN / "master.musicxml"
    if "edit" in request:
        changed = RUN / "edited.musicxml"
        interval = apply_edit(source, changed, request["edit"])
        if optical and interval is not None:
            part, octave = interval
            octaves = {**optical.get("instrumentOctaves", {}), str(part): octave}
            optical = dict(optical, instrumentOctaves=octaves)
        source = changed
    midi_info = None
    if source.suffix in MIDI_SUFFIXES:
        progress("转录 MIDI")
        tonality, midi_info = import_midi(
            source, master, request.get("key", "auto"), Path(request["name"]).stem
        )
    else:
        imported = RUN / "imported.musicxml"
        convert(source, imported, companion=companion if companion.exists() else None)
        choice = request.get("key", "auto")
        if optical_input and optical["kind"] == "numbered":
            # 简谱识读已按谱头与中途调号逐小节计算实音，不能用首调再覆盖全曲。
            choice = "auto"
        tonality = resolve(imported, master, choice, request.get("source_id"))
    xml_input(master)
    return master, tonality, optical, midi_info


def optical_warnings(optical):
    """提示需要人工核对的记谱位置，列表按类型截取，完整证据保留在 info 中。"""
    warnings = []
    if optical.get("unplacedHairpins"):
        spots = "、".join(
            f"第 {page} 页声部 {part}（页内第 {bar} 小节）"
            for page, part, bar in optical["unplacedHairpins"][:8]
        )
        warnings.append(
            "以下渐强或渐弱记号的起止位置待校对，已单独恢复相应小节的音符。"
            + spots
            + "。"
        )
    for scope in optical.get("octaveRanges", []):
        if scope["provisional"]:
            warnings.append(
                f"第 {scope['page']} 页行首有八度标记，未见截止线。"
                f"草稿暂按第 {scope['first']}–{scope['last']} 小节同一八度范围处理，请对照原谱确认。"
            )
    if optical.get("octaveReview"):
        positions = "、".join(optical["octaveReview"][:6])
        warnings.append(
            "以下八度标记需要对照原页核对覆盖范围和实音。" + positions + "。"
        )
    if optical.get("columnPages"):
        warnings.append("已按纵向和弦与拍数重建简谱，请核对连音线和声部分配。")
    if optical.get("dualReadBars"):
        positions = "、".join(
            f"声部 {p} 第 {b} 小节" for p, b in optical["dualReadBars"][:10]
        )
        warnings.append(
            "两次识读在这些小节的音高或节奏上有分歧，请打开原页校对并保存修改。"
            + positions
            + "。"
        )
    if optical.get("headCountReview"):
        positions = "、".join(
            f"第 {bar} 小节谱表 {staff}（图上 {count}，草稿 {draft}）"
            for _, bar, staff, count, draft in optical["headCountReview"][:8]
        )
        warnings.append("这些位置检测到的符头数与草稿音符数不同。" + positions + "。")
    if optical.get("missingPartBars"):
        positions = "、".join(
            f"声部 {part} 第 {bar} 小节" for part, bar in optical["missingPartBars"][:8]
        )
        warnings.append(
            "谱表的小节编号未能对齐，请核对原页的这些位置。" + positions + "。"
        )
    if optical.get("irregularBars"):
        positions = "、".join(
            f"{p} 第 {b} 小节" for p, b in optical["irregularBars"][:6]
        )
        warnings.append(
            "这些小节的识读时值与拍号有出入，请对照原页核对：" + positions + "。"
        )
    return warnings


def render_staff(staff, generated, parts):
    """排印 PDF 并返回可展示的页码。只允许裁掉自动生成谱中的空白页。"""
    pdf = OUTPUT / PREVIEWS["staff"]
    style = EXPERIMENT / "tools" / ("ensemble.mss" if parts >= 7 else "chamber.mss")
    musescore_batch(
        [{"in": str(staff), "out": str(pdf)}],
        RUN / "staff.log",
        runtime=RUN / "musescore",
        style=style if generated else None,
    )
    total, visible = rasterize(
        pdf, OUTPUT / "五线谱分页", RUN, OUTPUT / PREVIEWS["page"]
    )
    if generated and len(visible) != total:
        discard_empty_generated_pages(pdf, RUN, visible)
        visible = list(range(1, len(visible) + 1))
    return visible


def render_numbered(numbered):
    """检查简谱 SVG，同时按首次出现的顺序记录谱头和中途调号。"""
    svg = OUTPUT / PREVIEWS["numbered"]
    numbered_svg(numbered, svg)
    if ET.parse(svg).getroot().tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("Invalid SVG")
    keys = re.findall(r"(?:^K:|\[K:)([^\]\s]+)", numbered.read_text(), re.M)
    return list(dict.fromkeys(keys))[:16]


def render_previews(master, generated, info, files, warnings):
    """每种预览独立登记到 files，单项失败仍允许下载已校验的可编辑谱。"""
    stage_staff = RUN / "staff.musicxml"
    stage_numbered = RUN / "display.123"
    sources = []
    voice_mode = info.get("voicing", "auto")
    optical = info.get("optical")
    staff_verified = False
    progress("绘制展示谱")
    try:
        try:
            derive(
                master,
                stage_staff,
                stage_numbered,
                note_sources=sources,
                voice_mode=voice_mode,
            )
        except Exception as exc:
            # 某些复杂节奏无法写为 .123，单独派生五线谱与编辑映射。
            traceback.print_exc()
            warnings.append("首调简谱预览未生成。" + readable_error(exc))
            derive(master, stage_staff, note_sources=sources, voice_mode=voice_mode)
        if generated:
            # 分声部与补连音可改变可见符头数量，实音事件和小节总时值必须保持一致。
            original, bars = performance(master)
            engraved, engraved_bars = performance(stage_staff)
            if bars != engraved_bars or sounding_tracks(original) != sounding_tracks(
                engraved
            ):
                raise ValueError("展示谱的实音或小节时值核验未通过。")
            info["verifiedEvents"] = sum(original.values())
        # 谱面通过校验即可生成编辑器，即使后续 MuseScore 排印失败。
        staff_verified = True
        info["staffPages"] = render_staff(stage_staff, generated, info["parts"])
        files.extend(["staff", "page"])
    except Exception:
        traceback.print_exc()

    if stage_numbered.is_file():
        try:
            info["keys"] = render_numbered(stage_numbered)
            files.append("numbered")
        except Exception:
            traceback.print_exc()
            warnings.append("首调简谱预览未能生成。")

    if staff_verified:
        try:
            editor = OUTPUT / "editor"
            editor.mkdir(exist_ok=True)
            info["editorPages"] = build_editor(
                master,
                stage_staff,
                sources,
                editor,
                optical_staff=bool(optical and optical.get("kind") == "staff"),
            )
            files.append("editor")
        except Exception:
            traceback.print_exc()
            warnings.append("这份谱的交互编辑视图未能生成。")

    # 仅对识谱稿尝试用已生成的编辑器页面补救。分页成功后再替换正式 PDF。
    if optical and "staff" not in files and "editor" in files:
        try:
            from editor_pdf import editor_pdf

            staged = RUN / "editor-preview.pdf"
            editor_pdf(OUTPUT / "editor", info["editorPages"], staged)
            _, visible = rasterize(
                staged, OUTPUT / "五线谱分页", RUN, OUTPUT / PREVIEWS["page"]
            )
            staged.replace(OUTPUT / PREVIEWS["staff"])
            info.update(staffPages=visible, staffRenderer="Verovio")
            files.extend(["staff", "page"])
            warnings.append("五线谱 PDF 采用编辑器排版，请对照原页核对节奏和声部。")
        except Exception:
            traceback.print_exc()
    if "staff" not in files:
        warnings.append("五线谱预览未能完整生成。")


def run():
    request = json.loads((WORK / "request.json").read_text())
    master, tonality, optical, midi_info = build_master(request)
    target = request["format"]
    progress("转换并回读校验")
    editable = OUTPUT / FORMATS[target][0]
    convert(master, editable, numbered=target == "jianpu")

    root = ET.parse(master).getroot()
    parts = root.findall("part")
    generated = root.find(GENERATED) is not None
    info = {
        "parts": len(parts),
        "bars": max((len(p.findall("measure")) for p in parts), default=0),
        "tonality": tonality,
        "renderVersion": BUILD,
    }
    files = ["editable"]
    warnings = []
    if optical:
        info["optical"] = optical
        warnings.extend(optical_warnings(optical))
    if midi_info is not None:
        info["midi"] = midi_info
    if generated:
        info["voicing"] = request.get("voicing", "auto")

    render_previews(master, generated, info, files, warnings)
    if target == "abc":
        # 正文供阅读，下载的 ABC 留有回读母谱所需的补充数据。
        lines = editable.read_text().splitlines()
        body = "\n".join(line for line in lines if not line.startswith("% SCORES "))
        (OUTPUT / "ABC正文.txt").write_text(body)
        files.append("abc-text")
    return {"state": "done", "files": files, "info": info, "warnings": warnings}


if __name__ == "__main__":
    try:
        result = run()
    except Exception as exc:
        traceback.print_exc()
        result = {"state": "failed", "error": readable_error(exc)}
    record(RUN / "result.json", result)
