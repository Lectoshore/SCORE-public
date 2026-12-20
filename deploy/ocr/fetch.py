"""下载上游的两个源码包。只有摘要和目录结构都符合预期才交给 CMake。"""

import hashlib
import tarfile
import time
import urllib.request
from pathlib import Path

ARCHIVES = {
    "leptonica-1.87.0": (
        "https://github.com/DanBloomberg/leptonica/releases/download/1.87.0/leptonica-1.87.0.tar.gz",
        "c73363397f96eb1295602bf44d708a994ad42046c791bf03ea0505d829bdb6a7",
    ),
    "tesseract-5.5.6": (
        "https://codeload.github.com/tesseract-ocr/tesseract/tar.gz/refs/tags/5.5.6",
        "0344a7f4dee60cb59aa3898537db71e704657e7ed5d1ab3d4abf21f15c8a6cdd",
    ),
}


def download(url: str) -> bytes:
    # 限制构建期间的网络读取量。临时断线重试，校验失败则立即终止。
    limit = 32 << 20
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=90) as stream:
                if not stream.url.startswith("https://"):
                    raise ValueError("上游重定向目标需要 HTTPS")
                data = stream.read(limit + 1)
                if len(data) > limit:
                    raise ValueError("OCR 源码包超出大小上限")
                return data
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def fetch(name: str, url: str, digest: str):
    archive = Path(f"{name}.tar.gz")
    data = archive.read_bytes() if archive.is_file() else download(url)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{name} 的 SHA-256 不匹配")
    print(f"{name}  SHA-256 {digest}", flush=True)
    if not archive.exists():
        archive.write_bytes(data)
    if Path(name).exists():
        raise FileExistsError(f"请使用空构建目录，已存在 {name}")
    with tarfile.open(archive, "r:gz") as src:
        for member in src:
            path = Path(member.name)
            if (
                not (member.isfile() or member.isdir())
                or ".." in path.parts
                or path.parts[:1] != (name,)
            ):
                raise ValueError(f"{name} 的归档结构异常")
        src.extractall(filter="data")


if __name__ == "__main__":
    for package, (url, checksum) in ARCHIVES.items():
        fetch(package, url, checksum)
