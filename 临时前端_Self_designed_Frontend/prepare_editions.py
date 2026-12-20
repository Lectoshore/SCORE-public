"""将固定版本的 OpenScore 公开谱源转成供识谱任务只读查询的页索引。"""

import fcntl
import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from settings import EXAMPLES, EXPERIMENT, RUNTIME

sys.path.insert(0, str(EXPERIMENT))
from masters import schema_check  # noqa: E402
from render_views import musescore_batch  # noqa: E402


def render_sources(source_dir, catalogue, build, runtime):
    """同一批次导出 PDF 和 MusicXML，确保两种输出使用同一版排版。"""
    jobs = []
    for name in catalogue:
        target = build / Path(name).stem
        target.mkdir()
        jobs.append(
            {
                "in": str(source_dir / name),
                "out": [
                    str(target / "score.pdf"),
                    str(target / "score.musicxml"),
                ],
            }
        )
    musescore_batch(jobs, RUNTIME / "出版谱准备.log", runtime=runtime)


def build_thumbnails(folder, pdf, count):
    """先按识谱用的比例栅格化，再缩成用于整页比对的灰度小图。"""
    subprocess.run(
        [
            "pdftoppm",
            "-scale-to",
            "2200",
            "-gray",
            "-png",
            pdf,
            folder / "thumb",
        ],
        check=True,
        timeout=45,
    )
    thumbs = sorted(
        folder.glob("thumb-*.png"),
        key=lambda path: int(path.stem.split("-")[-1]),
    )
    if len(thumbs) != count:
        raise ValueError("公开谱面缺页")
    for thumb in thumbs:
        with Image.open(thumb) as img:
            reduced = img.convert("L")
            reduced.thumbnail((240, 240), Image.Resampling.BOX)
        reduced.save(thumb)
    return [thumb.name for thumb in thumbs]


def index_edition(build, name, item):
    folder = build / Path(name).stem
    score = folder / "score.musicxml"
    schema_check(score)
    root = ET.parse(score)
    bars = root.findall("part")[0].findall("measure")
    # 按第一声部换页位置切分所有声部，每页从本页起点取到下一页起点之前。
    starts = [
        0,
        *(
            i
            for i, bar in enumerate(bars)
            if i and bar.find("print[@new-page='yes']") is not None
        ),
        len(bars),
    ]
    pdf = folder / "score.pdf"
    info = subprocess.check_output(["pdfinfo", pdf], text=True)
    count = int(re.search(r"^Pages:\s+(\d+)", info, re.M)[1])
    if count != len(starts) - 1 or any(
        len(part.findall("measure")) != len(bars) for part in root.findall("part")
    ):
        raise ValueError(f"页码和小节索引无法对应：{name}")
    thumbnails = build_thumbnails(folder, pdf, count)
    title = re.sub(r"^\d+_", "", item["source"].split("/")[-2]).replace("_", " ")
    composer = item["source"].split("/")[1].split(",")[0]
    return {
        "id": folder.name,
        "title": f"{composer} · {title}",
        "url": item["musescore"],
        "sourceSha256": item["sha256"],
        "pageCuts": starts,
        "thumbnails": thumbnails,
    }


def prepare():
    source_dir = EXPERIMENT / "references"
    catalogue = json.loads((source_dir / "published.json").read_text())
    # 版本号同时覆盖排版规则和谱源内容，任一变化都应生成新目录。
    signature = hashlib.sha256(b"MuseScore-4.6.5-editions-v2")
    for name, item in sorted(catalogue.items()):
        digest = hashlib.sha256((source_dir / name).read_bytes()).hexdigest()
        if digest != item["sha256"]:
            raise ValueError(f"公开谱源的校验值发生变化：{name}")
        signature.update(digest.encode())
    directory = EXAMPLES / "公开出版谱"
    directory.mkdir(parents=True, exist_ok=True)
    version = signature.hexdigest()[:20]
    RUNTIME.mkdir(exist_ok=True, parents=True)
    with (RUNTIME / "出版谱准备.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        release = directory / version
        if not release.is_dir():
            with TemporaryDirectory(dir=directory, prefix=".build-") as temp:
                build = Path(temp) / "edition"
                build.mkdir()
                render_sources(source_dir, catalogue, build, Path(temp) / "musescore")
                entries = [
                    index_edition(build, name, item) for name, item in catalogue.items()
                ]
                (build / "manifest.json").write_text(
                    json.dumps(entries, ensure_ascii=False, indent=2)
                )
                build.rename(release)
        # 锁内先发布完整目录，再原子切换版本指针，避免并发任务读取半份索引。
        pointer = directory / ".current.new"
        pointer.write_text(version)
        pointer.replace(directory / "current")


if __name__ == "__main__":
    prepare()
