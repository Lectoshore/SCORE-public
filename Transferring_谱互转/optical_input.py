"""离线识读五线谱与首调简谱。_Read staff notation and movable-do jianpu offline.
返回可编辑的 MusicXML 草稿和原页核对项。_Return an editable MusicXML draft and a page review checklist.
"""

import json
import os
import re
import subprocess
import warnings
import xml.etree.ElementTree as ET
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from exchange import reset_length_notation
from numbered_keys import (
    anchors,
    correct_pitches,
    image_words,
    page_schedule,
    pdf_words,
)
from numbered_print import (
    PrintedPage,
    numbered_octaves,
    replace_columns,
    rhythm_from_columns,
)
from PIL import Image, ImageOps, UnidentifiedImageError
from tonality import KEYS, MINOR_KEYS, attrs_of, set_key

EXPERIMENT = Path(__file__).resolve().parent
TOOLS = EXPERIMENT.parent / ".conda/tools"
OMR = TOOLS / "omr"
IMAGES = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".webp": "WEBP",
    ".tif": "TIFF",
    ".tiff": "TIFF",
}
SUFFIXES = {".pdf", *IMAGES}
MAX_PAGES = 16
MAX_PIXELS = 36_000_000
LONG_EDGE = 2600


def prepare_pages(source, work, long_edge=LONG_EDGE):
    suffix = source.suffix.lower()
    pages = []
    if suffix == ".pdf":
        with source.open("rb") as f:
            header = f.read(1024)
        if not header.lstrip().startswith(b"%PDF-"):
            raise ValueError("PDF 文件头无效，请重新导出。")
        info = subprocess.run(["pdfinfo", source], capture_output=True, timeout=15)
        listing = info.stdout.decode("utf-8", "replace")
        found = re.search(r"^Pages:\s+(\d+)", listing, re.M)
        if (
            info.returncode
            or not found
            or re.search(r"^Encrypted:\s+yes", listing, re.M)
        ):
            raise ValueError("无法打开 PDF，请上传完整、无密码的 PDF。")
        count = int(found[1])
        if not 1 <= count <= MAX_PAGES:
            raise ValueError(f"一次支持 1–{MAX_PAGES} 页，请按乐章拆分。")
        prefix = work / "raster"
        result = subprocess.run(
            ["pdftoppm", "-scale-to", str(long_edge), "-gray", "-png", source, prefix],
            capture_output=True,
            timeout=150,
        )
        files = sorted(
            work.glob("raster-*.png"), key=lambda p: int(p.stem.split("-")[-1])
        )
        if result.returncode or len(files) != count:
            raise ValueError("PDF 有页面未能完整展开，请重新导出。")
        for index, path in enumerate(files, 1):
            dest = work / f"page-{index}.png"
            path.replace(dest)
            pages.append(dest)
    elif suffix in IMAGES:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(source) as frames:
                    if frames.format != IMAGES[suffix]:
                        raise ValueError("图片内容与文件扩展名不一致。")
                    # 逐帧读取 TIFF，无需预先遍历。_Read TIFF frames without a full scan up front.
                    # 多探测一帧检查是否超限。_Probe one extra frame to check the limit.
                    for i in range(MAX_PAGES + 1):
                        try:
                            frames.seek(i)
                        except EOFError:
                            break
                        if i >= MAX_PAGES or (i and frames.format != "TIFF"):
                            raise ValueError(
                                f"多页图片请使用不超过 {MAX_PAGES} 页的 TIFF 或 PDF。"
                            )
                        if frames.width * frames.height > MAX_PIXELS:
                            raise ValueError("单页超过 3600 万像素，请缩小后上传。")
                        page = ImageOps.exif_transpose(frames)
                        page.thumbnail((long_edge, long_edge), Image.Resampling.LANCZOS)
                        if "A" in page.getbands() or "transparency" in page.info:
                            rgba = page.convert("RGBA")
                            white = Image.new("L", page.size, 255)
                            white.paste(rgba.convert("L"), mask=rgba.getchannel("A"))
                            page = white
                        dest = work / f"page-{i + 1}.png"
                        page.convert("L").save(dest)
                        pages.append(dest)
        except (
            UnidentifiedImageError,
            OSError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
        ) as exc:
            raise ValueError(
                "图片无法解码或分辨率过高，请导出清晰的 PNG 或 JPEG。"
            ) from exc
    else:
        raise ValueError("请选择 PDF、PNG、JPEG、WebP 或 TIFF。")
    return pages


def staff_lines(gray):
    width, height = gray.size
    black = gray.point(lambda v: 255 if v < 200 else 0).tobytes()
    min_run = max(45, round(width * 0.15))
    line = re.compile(b"\\xff{" + str(min_run).encode() + b",}")
    spans = {
        y: [m.span() for m in line.finditer(black[y * width : (y + 1) * width])]
        for y in range(height)
    }
    for y, runs in spans.items():
        for x1, x2 in runs:
            for step in range(4, min(32, height // 25) + 1):
                if all(
                    any(
                        min(x2, b) - max(x1, a) >= min_run * 0.8
                        for dy in (-1, 0, 1)
                        for a, b in spans.get(y + n * step + dy, ())
                    )
                    for n in (1, 2, 3, 4)
                ):
                    return True
    return False


def page_kind(path):
    with Image.open(path) as image:
        if min(image.size) < 96:
            raise ValueError("谱面分辨率过低，请上传清晰原页。")
        small = image.convert("L")
        small.thumbnail((1500, 1800), Image.Resampling.LANCZOS)
        if not small.point(lambda v: 255 if v < 180 else 0).getbbox():
            raise ValueError("检测到空白谱页，请移除空白页后重试。")
        # 扫描件的谱线可能偏浅、偏细或略有倾斜。_Scanned staff lines may be faint, thin or slightly skewed.
        for angle in (0, -1, 1, -2, 2):
            gray = (
                small.rotate(angle, resample=Image.Resampling.BILINEAR, fillcolor=255)
                if angle
                else small
            )
            if staff_lines(gray):
                return "staff"
    return "numbered"


def run_engine(command, env, work, timeout, engine):
    with (work / "engine.log").open("ab") as log:
        try:
            result = subprocess.run(
                command, cwd=work, env=env, stdout=log, stderr=log, timeout=timeout
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError(f"{engine} 识读超时，请减少页数或裁出清晰谱行。") from exc
    if result.returncode:
        raise ValueError(f"{engine} 无法完整识读此谱，请核对谱种、清晰度和页面方向。")


def score_xml(raw):
    if len(raw) > 48 * 1024**2 or b"<!ENTITY" in raw or b"<![INCLUDE" in raw:
        raise ValueError("识读输出过大或结构异常，请按乐章拆分。")
    doc = ET.fromstring(raw)
    if (
        doc.tag != "score-partwise"
        or not doc.findall("part")
        or not doc.findall(".//note/pitch")
    ):
        raise ValueError("只识别到版面或小节线，没有读到有音高的音符。")
    if len(doc.findall("part")) > 64 or len(doc.findall(".//note")) > 35000:
        raise ValueError("识读输出超过 64 声部或 35,000 音符，请按乐章拆分。")
    doc.set("version", "4.0")
    return doc


def read_zipped(z, name):
    if z.getinfo(name).file_size > 48 * 1024**2:
        raise ValueError("识读输出过大，请拆分乐谱。")
    return z.read(name)


def measured_interline(page):
    with Image.open(page) as image:
        width = min(1050, image.width)
        rows = image.convert("L").resize((width, image.height), Image.Resampling.BOX)
        ink = rows.point(lambda v: 255 if v < 195 else 0).tobytes()
    run = re.compile(b"\\xff{" + str(max(36, width // 7)).encode() + b",}")
    bands = []
    for y in range(rows.height):
        if run.search(ink, y * width, (y + 1) * width) is None:
            continue
        if not bands or y > bands[-1][-1] + 1:
            bands.append([])
        bands[-1].append(y)
    centers = [(g[0] + g[-1]) / 2 for g in bands]
    sizes = []
    for i in range(len(centers) - 4):
        step = (centers[i + 4] - centers[i]) / 4
        if 5 <= step <= 80 and all(
            abs(centers[i + j] - centers[i] - step * j) < max(1.5, step * 0.11)
            for j in (1, 2, 3)
        ):
            sizes.append(round(step))
    if not sizes:
        return None
    most = Counter(sizes).most_common(1)[0][0]
    if any(abs(s - most) > max(2, most * 0.20) for s in sizes):
        return None
    return most


def staff_score(pages, work, interline=None):
    app = OMR / "audiveris-5.11.0/opt/audiveris"
    home, cache, tmp, output = (
        work / name for name in ("home", "java-cache", "tmp", "audiveris")
    )
    for folder in (home, cache, tmp, output):
        folder.mkdir(exist_ok=True)
    source = pages[0]
    if len(pages) > 1:
        source = work / "sheets.tif"
        with Image.open(pages[0]) as first:

            def others():
                for file in pages[1:]:
                    with Image.open(file) as im:
                        yield im.convert("L")

            first.save(source, save_all=True, append_images=others(), compression="raw")
    env = {
        **os.environ,
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / "config"),
        "XDG_CACHE_HOME": str(cache),
        "XDG_DATA_HOME": str(home / "data"),
        "TESSDATA_PREFIX": str(OMR / "tessdata"),
        "OMP_THREAD_LIMIT": "1",
    }
    lib = app / "lib/app"
    command = [
        app / "lib/runtime/bin/java",
        "-Xms64m",
        "-Xmx1400m",
        "-XX:ActiveProcessorCount=2",
        "-Djava.awt.headless=true",
        "-Dfile.encoding=UTF-8",
        "-Djpackage.app-version=5.11.0",
        "-Duser.home=" + str(home),
        "-Djava.io.tmpdir=" + str(tmp),
        "-Dorg.bytedeco.javacpp.cachedir=" + str(cache),
        "--add-exports=java.desktop/sun.awt.image=ALL-UNNAMED",
        "--enable-native-access=ALL-UNNAMED",
        "-cp",
        str(lib / "audiveris.jar") + os.pathsep + str(lib / "*"),
        "Audiveris",
        "-batch",
        "-transcribe",
        "-export",
        "-output",
        output,
        *(
            [
                "-option",
                f"org.audiveris.omr.sheet.Scale.defaultInterlineSpecification={interline}",
            ]
            if interline
            else []
        ),
        "--",
        source,
    ]
    run_engine(command, env, work, min(850, 120 + len(pages) * 55), "五线谱")
    archives, books = list(output.rglob("*.mxl")), list(output.rglob("*.omr"))
    if len(archives) != 1 or len(books) != 1:
        raise ValueError("五线谱未识读成一个完整乐章，请按乐章拆分并检查各页。")
    with ZipFile(books[0]) as z:
        book = ET.fromstring(read_zipped(z, "book.xml"))
    completed = {int(p.get("sheet-number")) for p in book.findall("score/page")}
    if completed != set(range(1, len(pages) + 1)):
        raise ValueError("五线谱有页面未被读入乐章，请分段检查或重新扫描。")

    def read_score(file):
        with ZipFile(file) as z:
            entry = ET.fromstring(read_zipped(z, "META-INF/container.xml")).find(
                ".//{*}rootfile"
            )
            return score_xml(read_zipped(z, entry.attrib["full-path"]))

    root = read_score(archives[0])
    sequences = [
        tuple(m.get("number") for m in part.findall("measure"))
        for part in root.findall("part")
    ]
    if len(set(sequences)) > 1:
        from staff_archive import recover_wedges

        try:
            repaired = recover_wedges(books[0], command, env, work)
            if repaired:
                candidate = read_score(repaired[0])
                complete = max(sequences, key=len)
                if (
                    len(candidate.findall("part")) == len(sequences)
                    and all(
                        tuple(m.get("number") for m in part.findall("measure"))
                        == complete
                        for part in candidate.findall("part")
                    )
                    and len(candidate.findall(".//note/pitch"))
                    >= len(root.findall(".//note/pitch"))
                ):
                    root = candidate
                    (work / "recovered-hairpins.json").write_text(
                        json.dumps(repaired[1])
                    )
        except (ValueError, OSError, ET.ParseError, subprocess.SubprocessError):
            pass
    identification = root.find("identification")
    if identification is not None:
        for source_tag in identification.findall("source"):
            identification.remove(source_tag)
        misc = identification.find("miscellaneous")
        if misc is not None:
            for field in misc.findall("miscellaneous-field"):
                if (field.get("name") or "").lower().startswith("source-"):
                    misc.remove(field)
    return root


def explicit_voice_gaps(root):
    # forward 表示单个声部中的空拍。_A forward element marks silence in one voice.
    # 若 backup 只退到小节中途，改为退回小节起点。_Extend a partial backup to the start of the measure.
    # 在声部开头补等长休止，保持原起音位置。_Fill the extra time with a leading rest to preserve every onset.
    for part in root.findall("part"):
        division = 1
        for bar in part.findall("measure"):
            cursor = 0
            branch_note = None
            children = list(bar)
            for i, n in enumerate(children):
                if n.tag == "attributes":
                    division = int(n.findtext("divisions", str(division)))
                if n.tag not in {"note", "backup", "forward"}:
                    continue
                length = int(n.findtext("duration", "0"))
                if n.tag == "note":
                    branch_note = n
                    if n.find("chord") is None:
                        cursor += length
                    continue
                following = None
                for child in children[i + 1 :]:
                    if child.tag == "backup":
                        break
                    if (
                        child.tag in {"note", "forward"}
                        and child.find("voice") is not None
                    ):
                        following = child
                        break
                if n.tag == "backup":
                    branch_note = None
                    remainder = cursor - length
                    if remainder < 0:
                        raise ValueError(
                            "五线谱识读出现越过小节起点的声部，请逐行核对。"
                        )
                    if remainder == 0:
                        cursor = 0
                        continue
                    neighbor = following
                    n.find("duration").text = str(cursor)
                    rest = ET.Element("note", {"print-object": "no"})
                    bar.insert(list(bar).index(n) + 1, rest)
                    voice = (
                        neighbor.findtext("voice", "1") if neighbor is not None else "1"
                    )
                    staff = neighbor.findtext("staff") if neighbor is not None else None
                    cursor = length = remainder
                else:
                    rest = ET.Element("note", {"print-object": "no"})
                    bar.insert(list(bar).index(n), rest)
                    bar.remove(n)
                    neighbor = following if following is not None else branch_note
                    voice = n.findtext("voice") or (
                        neighbor.findtext("voice", "1") if neighbor is not None else "1"
                    )
                    staff = n.findtext("staff") or (
                        neighbor.findtext("staff") if neighbor is not None else None
                    )
                    cursor += length
                ET.SubElement(rest, "rest")
                ET.SubElement(rest, "duration").text = str(length)
                ET.SubElement(rest, "voice").text = voice
                try:
                    reset_length_notation(rest, Fraction(length, division))
                except ValueError:
                    pass
                if staff:
                    ET.SubElement(rest, "staff").text = staff


def deskew(page, number, work):
    with Image.open(page) as image:
        small = image.convert("L")
        small.thumbnail((1000, 1400), Image.Resampling.LANCZOS)

        def density(angle):
            turned = (
                small.rotate(angle, resample=Image.Resampling.BILINEAR, fillcolor=255)
                if angle
                else small
            )
            rows = (
                turned.point(lambda v: 255 if v < 180 else 0)
                .resize((1, turned.height), Image.Resampling.BOX)
                .tobytes()
            )
            return sum(v * v for v in rows)

        baseline = density(0)
        candidates = [(density(i / 4), i / 4) for i in range(-12, 13) if i]
        strength, angle = max(candidates)
        if strength <= baseline * 1.025:
            return page
        dest = work / f"deskew-{number}.png"
        image.rotate(angle, Image.Resampling.BICUBIC, fillcolor=255).save(dest)
        return dest


def numbered_page(page, source, number, work, inherited, manual, previous_meter):
    """逐小节恢复音高与八度。_Restore pitches and octaves measure by measure.
    结合本页调号、前页末调和手动起始调。_Use this page’s keys, the last key on the prior page and the manual starting key.
    """
    with Image.open(page) as original:
        words = (
            pdf_words(source, number, original.size)
            if source.suffix.lower() == ".pdf"
            else []
        )
    # 保留 PDF 文字层时，字形和坐标必须对齐。_Keep PDF text glyphs aligned with their coordinates.
    # 仅在缺少文字层时先纠偏再识别。_Deskew before OCR only when the text layer is missing.
    if not words:
        page = deskew(page, number, work)
    with Image.open(page) as image:
        printed = PrintedPage(image)
        marks = anchors(words)
        evidence = "PDF 文字"
        graphic = printed.key_headers()
        if not words:
            words = image_words(page)
            marks = anchors(words)
            evidence = "图像文字"
        for gx, gy, gk in graphic:
            close = [
                m
                for m in marks
                if abs(gx - m[0]) < image.width * 0.05
                and abs(gy - m[1]) < image.width * 0.024
            ]
            if close and evidence == "PDF 文字" and any(m[2] != gk for m in close):
                raise ValueError(
                    f"第 {number} 页的调号字形与 PDF 文字层不一致，请用清晰截图核对。"
                )
            for m in close:
                marks.remove(m)
            marks.append((gx, gy, gk))
        if graphic:
            evidence = "调号字形"
        marks.sort(key=lambda m: (m[1], m[0]))
        systems = printed.systems(marks, words)
        if not inherited and not manual and not marks:
            raise ValueError("未读到简谱起始调号。请核对谱种，或在调性栏指定原谱的调。")
        # 谱头的 1=D 也含数字。_The key header 1=D also contains a digit.
        # 单凭调号无法确认有可读谱行。_A key marking alone cannot establish that a system is readable.
        if not systems and not any(
            re.search(r"[0-7]", w[4]) and "=" not in w[4] for w in words
        ):
            raise ValueError(f"第 {number} 页没有可核对的简谱数字，请裁出清晰谱行。")
        dest = work / f"numbered-{number}.musicxml"
        dolce = EXPERIMENT / "tools/dolce"
        rt = TOOLS / "dolce-runtime"
        env = {
            **os.environ,
            "OMR_MODELS": str(OMR / "models"),
            "PDFIUM_LIB_PATH": str(dolce / "libpdfium.so"),
            "RAYON_NUM_THREADS": "2",
            "OMP_NUM_THREADS": "1",
        }
        command = [
            rt / "ld-linux-x86-64.so.2",
            "--library-path",
            str(rt) + os.pathsep + str(dolce),
            dolce / "dolce",
            "omr",
            page,
            "--kind=jianpu",
            "-f",
            "musicxml",
            "-o",
            dest,
        ]
        run_engine(command, env, work, 120, "简谱")
        if not dest.is_file():
            raise ValueError(f"第 {number} 页没有生成可读的简谱。")
        root = score_xml(dest.read_bytes())
        from numbered_print import place_overlay_graces

        place_overlay_graces(root)
        counts = {len(p.findall("measure")) for p in root.findall("part")}
        if len(counts) != 1:
            raise ValueError(f"第 {number} 页各声部小节数不一致，请分声部校对。")
        count = counts.pop()
        printed_count = sum(len(s[2]) for s in systems)
        changed = False
        measures = None
        header_meters = printed.meters(graphic)
        meter_tag = root.find("part/measure/attributes/time")
        page_meter = header_meters[0] if header_meters else previous_meter
        if page_meter and meter_tag is not None:
            meter_tag.find("beats").text, meter_tag.find("beat-type").text = page_meter
        if printed_count:
            time = root.find("part/measure/attributes/time")
            if (
                time is not None
                and time.findtext("beats", "").isdigit()
                and time.findtext("beat-type", "").isdigit()
            ):
                provisional = page_schedule(
                    image, marks, printed_count, inherited, manual, words, systems
                )
                meter = Fraction(
                    4 * int(time.findtext("beats")), int(time.findtext("beat-type"))
                )
                measures = printed.read(root, provisional, systems, meter)
                if measures and len(root.findall("part/measure/attributes/time")) <= 1:
                    if any(m.find("note/chord") is not None for m in measures):
                        replace_columns(root, measures)
                        count, changes, changed = len(measures), provisional, True
                    else:
                        rhythm_from_columns(root, measures, meter)
        if not changed:
            changes = page_schedule(
                image, marks, count, inherited, manual, words, systems
            )
            correct_pitches(root, changes)
            if measures:
                numbered_octaves(root, measures, meter)
        if (
            printed_count
            and printed_count != count
            and any(
                b.get("number", "").startswith("X")
                for b in root.findall("part/measure")
            )
        ):
            raise ValueError(
                f"第 {number} 页的堆叠音符与小节线未能对齐，请裁出单个谱行或声部后重试。"
            )
    return root, count, changes, evidence, changed, measures is not None


def import_optical(
    source,
    destination,
    *,
    kind="auto",
    key="auto",
    compare_edition=False,
    progress=lambda m: None,
):
    """保留成功展开的原页供并排校对。_Keep rendered source pages for side-by-side review.
    识读失败时也尽量保留引擎日志。_Keep engine logs when possible, even if recognition fails.
    """
    source = source.resolve()
    private = destination.parent.resolve() / "optical"
    private.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="omr-", dir=destination.parent) as temp:
        work = Path(temp).resolve()
        try:
            result = recognize(
                source, destination, work, kind, key, progress, compare_edition
            )
            for i in range(1, result["pages"] + 1):
                (work / f"page-{i}.png").replace(private / f"page-{i}.png")
            return result
        finally:
            if (work / "engine.log").exists():
                (work / "engine.log").replace(private / "engine.log")


def head_count_review(root, evidence):
    from staff_evidence import HEADS

    issues = []
    for (pi, mi, si), row in evidence.rows.items():
        bars = root.findall("part")[pi].findall("measure")
        if mi >= len(bars):
            continue
        read = sum(
            n.find("pitch") is not None
            for n in bars[mi].findall("note")
            if int(n.findtext("staff", "1")) == si
        )
        count = sum(c in HEADS for c, x, y in row["symbols"])
        if read != count and (row["vector"] or count >= max(1, 0.65 * read)):
            issues.append([pi + 1, mi + 1, si, count, read])
    return issues[:100]


def read_staff(source, staff_pages, work, interline):
    """先按原页对齐小节。_Align measures with the source pages first.
    再用符头、附点、连线、谱号与八度线修正识读稿。_Refine the draft using noteheads, dots, curves, clefs and octave lines.
    """
    root = staff_score(staff_pages, work, interline)
    info = {}
    if (work / "recovered-hairpins.json").is_file():
        info["unplacedHairpins"] = json.loads(
            (work / "recovered-hairpins.json").read_text()
        )
    explicit_voice_gaps(root)
    from staff_alignment import align_staff
    from staff_evidence import (
        StaffEvidence,
        distinct_dots,
        ensure_tuplet_divisions,
        octave_range,
    )

    books = list((work / "audiveris").rglob("*.omr"))
    evidence = StaffEvidence(source, staff_pages, books[0], root, work)
    ensure_tuplet_divisions(root, evidence)
    original = (
        deepcopy(root)
        if evidence.last_vector is None
        and len(staff_pages) == 1
        and len(root.findall("part")) == 1
        and len(root.findall(".//note")) <= 500
        else None
    )
    info["alignedBars"] = align_staff(root, evidence)
    from staff_clefs import apply_clefs
    from staff_curves import printed_ties
    from staff_tail import recover_tail

    info["recoveredTailBars"] = recover_tail(root, evidence)
    info["dotCorrections"] = distinct_dots(root, evidence)
    info["tieCorrections"] = printed_ties(root, evidence)
    from staff_phrases import printed_phrases

    info["phraseCorrections"] = printed_phrases(root, evidence)
    info["clefCorrections"] = apply_clefs(root, evidence)
    info["octaveRanges"] = octave_range(root, evidence)
    info["headCountReview"] = head_count_review(root, evidence)
    log = (work / "engine.log").read_text(errors="replace")
    octave_issues = []
    for line in log.splitlines():
        problem = re.search(
            r"No chord linked to OctaveShiftInter.*?staff:(\d+).*?(OTTAVA [A-Z]+)",
            line,
        )
        if problem:
            sheet = re.search(r"\[[^]]*#(\d+)\]", line)
            number = sheet[1] if sheet else "1"
            octave_issues.append(f"第 {number} 页谱表 {problem[1]}")
    if octave_issues:
        info["octaveReview"] = list(dict.fromkeys(octave_issues))
    return root, info, original


def musical_bars(root):
    output = {}
    for i, part in enumerate(root.findall("part")):
        div = 1
        for j, bar in enumerate(part.findall("measure")):
            div = int(bar.findtext("attributes/divisions", str(div)))
            cursor = on = Fraction()
            events = []
            for n in bar:
                length = Fraction(int(n.findtext("duration", "0")), div)
                if n.tag in {"forward", "backup"}:
                    cursor += length * (1 if n.tag == "forward" else -1)
                if n.tag != "note":
                    continue
                if n.find("chord") is None:
                    on = cursor
                    cursor += length
                if n.find("pitch") is not None:
                    events.append(
                        (
                            n.findtext("pitch/step"),
                            n.findtext("pitch/alter", "0"),
                            n.findtext("pitch/octave"),
                            on,
                            length,
                        )
                    )
            output[i + 1, j + 1] = sorted(events)
    return output


def second_read(source, page, work, high=False):
    folder = work / ("higher-reading" if high else "second-reading")
    folder.mkdir()
    with Image.open(page) as original:
        scale = 3500 if high or max(original.size) >= 2550 else 2600
        out = folder / "page-1.png"
        if source.suffix.lower() == ".pdf":
            subprocess.run(
                [
                    "pdftoppm",
                    "-singlefile",
                    "-scale-to",
                    str(scale),
                    "-gray",
                    "-png",
                    source,
                    out.with_suffix(""),
                ],
                check=True,
                capture_output=True,
                timeout=90,
            )
        else:
            factor = scale / max(original.size)
            original.resize(
                tuple(round(factor * v) for v in original.size),
                Image.Resampling.LANCZOS,
            ).save(out)
    return read_staff(source, [out], folder, measured_interline(out))


def choose_reading(first, other, corroboration=None):
    """比较不同分辨率的识读稿。_Compare readings at different resolutions.
    拍数和符头数只用于筛选。_Use beat and notehead counts only to screen candidates.
    保留有分歧的小节供复核。_Flag measures with conflicting readings for review.
    """
    a, ai, ar = first
    b, bi, br = other
    am, bm = musical_bars(a), musical_bars(b)
    different = [
        list(k) for k in sorted(am.keys() | bm.keys()) if am.get(k) != bm.get(k)
    ]

    def defects(root, info):
        return 3 * len(irregular_bars(root)) + sum(
            min(4, abs(c - n)) for p, m, s, c, n in info["headCountReview"]
        )

    before, after = defects(a, ai), defects(b, bi)
    confirmed_extras = {}
    if corroboration is not None:
        independent = musical_bars(corroboration[0])
        missing_heads = {
            (p, m) for p, m, _, visible, read in bi["headCountReview"] if visible > read
        }
        for k in am.keys() & bm.keys() & independent.keys():
            if k in missing_heads or len(am[k]) != len(bm[k]) + 1:
                continue
            old_pitches, new_pitches, third_pitches = (
                Counter(event[:3] for event in notes)
                for notes in (am[k], bm[k], independent[k])
            )
            if new_pitches == third_pitches and new_pitches <= old_pitches:
                confirmed_extras[k] = 1
    eligible = (
        len(b.findall("part")) == len(a.findall("part"))
        and bm.keys() >= am.keys()
        and all(
            len(bm[k])
            + max(
                1 if len(am[k]) > 32 else 0,
                confirmed_extras.get(k, 0),
                sum(
                    max(0, n - c)
                    for part, bar, staff, c, n in ai["headCountReview"]
                    if (part, bar) == k
                ),
            )
            >= len(am[k])
            for k in am
        )
        and (not ai.get("octaveRanges") or bool(bi.get("octaveRanges")))
    )
    use_other = eligible and after < before
    root, info, original = other if use_other else first
    cross, cross_raw = (am, ar) if use_other else (bm, br)
    if (
        original is not None
        and cross_raw is not None
        and not (info.get("octaveRanges") or info.get("clefCorrections"))
    ):
        native = musical_bars(original)
        before_correction = musical_bars(cross_raw)
        chosen = musical_bars(root)
        for part_number, bar_number in sorted(
            native.keys() & chosen.keys() & cross.keys()
        ):
            k = (part_number, bar_number)
            # 两种分辨率下的原始识读一致。_The original readings agree at two resolutions.
            # 几何校正可能重新分配起音。_Geometric corrections may shift note onsets.
            # 两次识读都不支持调整时，保留原小节。_Keep the bar if neither reading supports the shift.
            if native[k] == chosen[k] or chosen[k] in (
                cross[k],
                before_correction.get(k),
            ):
                continue
            if native[k] != cross[k] or native[k] != before_correction.get(k):
                continue
            parent = root.findall("part")[part_number - 1]
            bar = parent.findall("measure")[bar_number - 1]
            saved = original.findall("part")[part_number - 1].findall("measure")[
                bar_number - 1
            ]
            if any(
                n.tag
                not in {
                    "note",
                    "backup",
                    "forward",
                    "barline",
                    "attributes",
                    "print",
                    "direction",
                }
                for n in saved
            ):
                continue
            index = list(parent).index(bar)
            parent.remove(bar)
            parent.insert(index, deepcopy(saved))
            info.setdefault("crossCheckedBars", []).append(list(k))
    info["dualReadBars"] = different[:100]
    return root, info, original


def consensus_bars(chosen, readings):
    """优先采用两种独立分辨率下识读一致的小节。_Prefer measures whose readings agree at two independent pixel scales."""
    root, info, _ = chosen
    if (
        info.get("octaveRanges")
        or info.get("clefCorrections")
        or len(root.findall("part")) != 1
    ):
        return
    from audit import xml_value

    part = root.find("part")
    bars = part.findall("measure")

    def contexts(score):
        active = {}
        result = []
        for measure in score.findall("part/measure"):
            before = dict(active)
            for attrs in measure.findall("attributes"):
                for value in attrs:
                    if value.tag in {
                        "divisions",
                        "time",
                        "key",
                        "clef",
                        "staves",
                        "transpose",
                    }:
                        active[value.tag, value.get("number", "1")] = xml_value(value)
            result.append((before, dict(active)))
        return result

    context = contexts(root)
    candidates = [
        (other, musical_bars(other))
        for other, details, _ in readings
        if len(other.findall("part")) == 1
        and len(other.findall("part/measure")) == len(bars)
        and not details.get("octaveRanges")
        and not details.get("clefCorrections")
        and contexts(other) == context
    ]
    if len(candidates) < 3:
        return
    selected = musical_bars(root)
    for j, bar in enumerate(bars):
        key = 1, j + 1
        votes = Counter(tuple(events[key]) for _, events in candidates)
        most, support = votes.most_common(1)[0]
        if support < 2 or tuple(selected[key]) == most:
            continue
        replacement = next(
            score.findall("part/measure")[j]
            for score, events in candidates
            if tuple(events[key]) == most
        )
        if any(
            n.tag
            not in {
                "attributes",
                "note",
                "backup",
                "forward",
                "barline",
                "print",
                "direction",
            }
            for n in replacement
        ):
            continue
        position = list(part).index(bar)
        part.remove(bar)
        part.insert(position, deepcopy(replacement))
        info.setdefault("crossCheckedBars", []).append([1, j + 1])


def recover_missing_bars(source, first, pages, work):
    root, details, _ = first
    sequences = [
        tuple(bar.get("number") for bar in part.findall("measure"))
        for part in root.findall("part")
    ]
    if len(set(sequences)) < 2 or any(
        bar.get("non-controlling") == "yes" for bar in root.findall("part/measure")
    ):
        return first
    longest = max(sequences, key=len)
    if (
        not all(n and n.isdigit() for n in longest)
        or len(set(longest)) != len(longest)
        or any(tuple(n for n in longest if n in set(seq)) != seq for seq in sequences)
    ):
        return first
    missing = [
        [index, n]
        for index, seq in enumerate(sequences, 1)
        for n in longest
        if n not in seq
    ]
    if not missing:
        return first
    details["missingPartBars"] = missing
    folder = work / "bar-recovery"
    folder.mkdir()
    from printed_pages import render_pdf_page

    try:
        if source.suffix.lower() == ".pdf":
            with Image.open(pages[0]) as image:
                scale = 3500 if max(image.size) == 3000 else 3000
            other_pages = [
                render_pdf_page(source, n, scale, folder / f"page-{n}")
                for n in range(1, len(pages) + 1)
            ]
        else:
            other_pages = []
            for n, page in enumerate(pages, 1):
                with Image.open(page) as original:
                    factor = (3500 if max(original.size) == 3000 else 3000) / max(
                        original.size
                    )
                    shape = tuple(max(1, round(v * factor)) for v in original.size)
                    dest = folder / f"page-{n}.png"
                    original.resize(shape, Image.Resampling.LANCZOS).save(dest)
                other_pages.append(dest)
        other = read_staff(source, other_pages, folder, None)
    except (ValueError, OSError, subprocess.SubprocessError):
        return first
    seqs = [
        tuple(bar.get("number") for bar in part.findall("measure"))
        for part in other[0].findall("part")
    ]
    if len(seqs) != len(sequences) or any(seq != longest for seq in seqs):
        return first
    other[1]["recoveredPartBars"] = missing
    return other


def recognize(source, destination, work, kind, key, progress, compare_edition):
    if kind not in {"auto", "staff", "numbered"}:
        raise ValueError("请选择原件谱种。")
    if source.stat().st_size > 8 * 1024**2:
        raise ValueError("单份文件最多 8 MiB。")
    pages = prepare_pages(source, work)
    if not pages:
        raise ValueError("未能读取任何谱页。")
    types = [page_kind(path) for path in pages]
    if kind == "auto":
        if len(set(types)) != 1:
            raise ValueError(
                "各页检测到不同谱种，请按五线谱和简谱分别上传，或手动指定原件谱种。"
            )
        kind = types[0]
    progress(f"识读{len(pages)}页" + ("五线谱" if kind == "staff" else "简谱"))
    info = {
        "kind": kind,
        "pages": len(pages),
        "engine": "Audiveris 5.11.0" if kind == "staff" else "Dolce 0.9.0",
        "review": True,
    }
    if kind == "staff":
        native = None
        if source.suffix.lower() == ".pdf":
            from printed_pages import native_scan_pages

            try:
                native = native_scan_pages(source, len(pages), work)
            except (OSError, ValueError, subprocess.SubprocessError):
                native = None
        # 仅在用户要求比对且整页匹配时采用出版谱。_Use a published edition only on request and after a full-page match.
        # 无法核实时仍按原页识读。_Read the source pages directly if the match is uncertain.
        if compare_edition:
            from edition_match import compare_edition as match_pages

            progress("逐页核对公开版谱面")
            try:
                match = match_pages(source, pages, native, work)
            except (OSError, ValueError, subprocess.SubprocessError):
                match = None
            if match:
                root, reference = match
                info.update(engine="公开版逐页核对", edition=reference, review=False)
                return save_recognition(root, destination, info)
            info["editionUnmatched"] = True
        if native:
            pages = native
            info["nativeScan"] = True
        elif source.suffix.lower() in {".tif", ".tiff"} and len(pages) > 1:
            with Image.open(source) as frames:
                for index in range(len(pages)):
                    frames.seek(index)
                    if max(frames.size) > LONG_EDGE:
                        folder = work / "tiff-staff"
                        folder.mkdir()
                        pages = prepare_pages(source, folder, 3500)
                        info["highResolutionTiff"] = True
                        break
        # 多页矢量谱含音符字形时，提高渲染分辨率。_Render multipage vector scores with note glyphs at higher resolution.
        # 这样可减少倚音、符杠和变音记号丢失。_This helps retain grace notes, beams and accidentals.
        if not native and source.suffix.lower() == ".pdf" and len(pages) > 1:
            from staff_glyphs import printed_symbols

            if any(
                0xE0A2 <= c <= 0xE0A4
                for c, x, y in printed_symbols(source, 1, (1000, 1400))
            ):
                prefix = work / "staff-vector"
                command = [
                    "pdftoppm",
                    "-scale-to",
                    "3500",
                    "-gray",
                    "-png",
                    source,
                    prefix,
                ]
                subprocess.run(command, check=True, timeout=180, capture_output=True)
                pages = sorted(
                    work.glob("staff-vector-*.png"),
                    key=lambda p: int(p.stem.rsplit("-", 1)[-1]),
                )
                if len(pages) != len(types):
                    raise ValueError("五线谱高清展开时发生缺页，请重新上传。")
        staff_pages, spaces = [], []
        for index, page in enumerate(pages, 1):
            spacing = measured_interline(page)
            if spacing is not None and 5 <= spacing < 12:
                with Image.open(page) as image:
                    factor = min(15 / spacing, 3200 / max(image.size), 2.0)
                    if factor > 1.1:
                        enlarged = work / f"staff-{index}.png"
                        image.resize(
                            (round(image.width * factor), round(image.height * factor)),
                            Image.Resampling.LANCZOS,
                        ).save(enlarged)
                        page, spacing = enlarged, round(spacing * factor)
            staff_pages.append(page)
            spaces.append(spacing)
        common = spaces[0] if all(spaces) and max(spaces) - min(spaces) <= 1 else None
        interline = (
            common if len(staff_pages) == 1 or source.suffix.lower() != ".pdf" else None
        )
        try:
            first = read_staff(source, staff_pages, work, interline)
        except ValueError:
            if len(staff_pages) != 1:
                raise
            root, details, _ = second_read(source, staff_pages[0], work)
            details["scaleRecovery"] = True
        else:
            if len(staff_pages) > 1:
                first = recover_missing_bars(source, first, staff_pages, work)
            root, details, _ = first
            if (
                len(staff_pages) == 1
                and len(root.findall("part")) == 1
                and len(root.findall(".//note")) <= 500
                and (
                    source.suffix.lower() != ".pdf"
                    or details["headCountReview"]
                    or irregular_bars(root)
                )
            ):
                try:
                    other = second_read(source, staff_pages[0], work)
                except (ValueError, subprocess.SubprocessError):
                    details["singleReading"] = True
                else:
                    primary = deepcopy(first)
                    chosen = choose_reading(primary, deepcopy(other))
                    if source.suffix.lower() != ".pdf" and chosen[1]["dualReadBars"]:
                        with Image.open(staff_pages[0]) as img:
                            need_larger = max(img.size) < 2550
                        if need_larger:
                            try:
                                third = second_read(source, staff_pages[0], work, True)
                            except (ValueError, subprocess.SubprocessError):
                                pass
                            else:
                                earlier = chosen[1]["dualReadBars"]
                                # 将第三次识读与已选结果比较。_Compare the third reading with the selected one.
                                # 只有落选结果能独立佐证。_Only the rejected reading is independent.
                                corroboration = (
                                    other if chosen[0] is primary[0] else first
                                )
                                chosen = choose_reading(chosen, third, corroboration)
                                consensus_bars(chosen, (first, other, third))
                                chosen[1]["dualReadBars"] = [
                                    list(k)
                                    for k in sorted(
                                        {
                                            tuple(v)
                                            for v in earlier + chosen[1]["dualReadBars"]
                                        }
                                    )
                                ][:100]
                    root, details, _ = chosen
        info.update(details)
        # 无升降号时 Audiveris 可能省略 key。_Audiveris may omit key when there are no sharps or flats.
        # 补零个升降号并去掉 mode，避免误判为大调。_Set fifths to zero and omit mode to avoid assuming major.
        # 用 implicitSignature 标记补全的调号。_Flag the inferred key with implicitSignature.
        for part in root.findall("part"):
            measure = part.find("measure")
            if measure is not None and measure.find("attributes/key") is None:
                attrs = attrs_of(measure)
                set_key(attrs, 0, "major")
                signature = attrs.find("key")
                signature.remove(signature.find("mode"))
                info["implicitSignature"] = True
    else:
        root, last, total, previous_meter = None, None, 0, None
        info["keyMarks"] = []
        info["columnPages"] = []
        for number, page in enumerate(pages, 1):
            # 手动调号只补第一页开头。_Apply the manual key only at the start of page one.
            # 翻页后沿用前页末调，直到出现新调号。_Carry the previous page’s final key forward until a new key appears.
            manual = key if number == 1 and key in KEYS + MINOR_KEYS else None
            reading = numbered_page(
                page, source, number, work, last, manual, previous_meter
            )
            if source.suffix.lower() == ".pdf" and not reading[4]:
                from printed_pages import render_pdf_page

                try:
                    alternate = render_pdf_page(
                        source, number, 2200, work / f"numbered-alt-{number}"
                    )
                    other = numbered_page(
                        alternate, source, number, work, last, manual, previous_meter
                    )
                except (OSError, ValueError, subprocess.SubprocessError):
                    other = None
                if other and other[4] and other[5] and other[1:3] == reading[1:3]:
                    reading = other
            sheet, count, changes, evidence, columns, verified = reading
            if columns:
                info["columnPages"].append(number)
            meters = sheet.findall("part/measure/attributes/time")
            if meters:
                previous_meter = (
                    meters[-1].findtext("beats"),
                    meters[-1].findtext("beat-type"),
                )
            for index, name in changes.items():
                if name != last or index or not total:
                    info["keyMarks"].append(
                        {
                            "page": number,
                            "bar": total + index + 1,
                            "key": name,
                            "source": "手动指定" if index == 0 and manual else evidence,
                        }
                    )
                last = name
            if root is None:
                root = sheet
            else:
                old, new = root.findall("part"), sheet.findall("part")
                if len(old) != len(new) or len(old) != 1:
                    raise ValueError("多页简谱的声部无法可靠对应，请分声部或逐页上传。")
                for i, bar in enumerate(new[0].findall("measure")):
                    bar.set("number", str(total + i + 1))
                    old[0].append(bar)
            total += count
    return save_recognition(root, destination, info)


def save_recognition(root, destination, info):
    info["notes"] = len(root.findall(".//note/pitch"))
    if not info["notes"] or len(root.findall(".//note")) > 35000:
        raise ValueError("识读未生成有效乐谱，或音符数超过 35,000。")
    info["irregularBars"] = irregular_bars(root)
    ET.ElementTree(root).write(destination, encoding="utf-8", xml_declaration=True)
    return info


def irregular_bars(root):
    """按最晚结束的声部核对拍号。_Check the meter against the latest voice ending.
    跳过标记为不完整的小节。_Skip measures marked as incomplete.
    返回原谱声部和小节编号。_Report source part IDs and measure numbers.
    """
    issues = []
    for p in root.findall("part"):
        div, meter = 1, None
        for bar in p.findall("measure"):
            elapsed = end = Fraction(0)
            for n in bar:
                if n.tag == "attributes":
                    div = int(n.findtext("divisions", str(div)))
                    beats, unit = n.findtext("time/beats"), n.findtext("time/beat-type")
                    if beats and unit and beats.isdigit() and int(unit):
                        meter = Fraction(int(beats) * 4, int(unit))
                if n.tag in {"note", "forward", "backup"} and n.find("chord") is None:
                    elapsed += Fraction(int(n.findtext("duration", "0")), div) * (
                        -1 if n.tag == "backup" else 1
                    )
                    end = max(end, elapsed)
            if meter and end != meter and bar.get("implicit") != "yes":
                issues.append([p.get("id"), bar.get("number")])
    return issues[:100]
