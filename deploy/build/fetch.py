"""首次构建时直连上游。摘要正确才发布文件，断线或收到错误页面时有限重试。"""

import hashlib
from pathlib import Path
import shutil
import sys
import time
from urllib.parse import urlsplit
from urllib.request import urlopen

# 上游文件、版本和 SHA-256 一起维护。目录和 URL 均不接受转谱用户输入。
RELEASES = {
    "MuseScore.AppImage": (
        "https://github.com/musescore/MuseScore/releases/download/v4.6.5/"
        "MuseScore-Studio-4.6.5.253511702-x86_64.AppImage",
        "193daa0ea18bcfa90a47145a842275b8069b7b2b8d153e562b15fab5fe50fcaf",
    ),
    "audiveris.deb": (
        "https://github.com/Audiveris/audiveris/releases/download/5.11.0/"
        "Audiveris-5.11.0-ubuntu22.04-x86_64.deb",
        "ae714594f40e54b1a4951fc3f914f08ae38fe5d07b7f2283b1a904fdb6e0a318",
    ),
    "dolce.tar.gz": (
        "https://github.com/lodebar2026/dolce/releases/download/v0.9.0/"
        "dolce-cli-0.9.0-linux-x64.tar.gz",
        "c853f7169e03dd0cf9574a3b90801831adf4703f288302dabd4c1b97b2980056",
    ),
    "eng.traineddata": (
        "https://raw.githubusercontent.com/tesseract-ocr/tessdata/4.1.0/eng.traineddata",
        "daa0c97d651c19fba3b25e81317cd697e9908c8208090c94c3905381c23fc047",
    ),
    "libxml2.tar.xz": (
        "https://download.gnome.org/sources/libxml2/2.15/libxml2-2.15.4.tar.xz",
        "98087fd181d9070724f3fbc65c7377db03038eb92bd882374daff44940138821",
    ),
}


def matches(path, expected):
    if path.is_symlink() or not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == expected


def fetch(name):
    url, expected = RELEASES[name]
    path = Path(name)
    if matches(path, expected):
        return
    partial = path.with_suffix(path.suffix + ".part")
    for attempt in range(4):
        try:
            with urlopen(url, timeout=120) as response:
                if response.status != 200 or urlsplit(response.url).scheme != "https":
                    raise OSError("上游响应不完整或协议异常")
                with partial.open("xb") as stream:
                    shutil.copyfileobj(response, stream, 1024 * 1024)
            if not matches(partial, expected):
                raise OSError("SHA-256 校验失败")
            partial.replace(path)
            print(name, expected, flush=True)
            return
        except OSError as exc:
            print(name, type(exc).__name__, "下载或校验失败", flush=True)
            if attempt == 3:
                raise SystemExit(f"请检查网络或上游版本后重新构建 {name}") from None
            time.sleep(2**attempt)
        finally:
            partial.unlink(missing_ok=True)


if __name__ == "__main__":
    for filename in sys.argv[1:]:
        fetch(filename)
