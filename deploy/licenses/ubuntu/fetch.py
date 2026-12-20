"""下载历史 Ubuntu 系统包的精确源码，校验每个文件后才写入目标名。"""

import argparse
import csv
import hashlib
import os
import re
import sys
import tempfile
from http.client import HTTPException
from pathlib import Path
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, build_opener

HERE = Path(__file__).resolve().parent
ARCHIVE = "https://archive.ubuntu.com/ubuntu/"
SNAPSHOT = "https://snapshot.ubuntu.com/ubuntu/20261219T210000Z/"
BLOCK = 256 * 1024


class Direct(HTTPRedirectHandler):
    # 只尝试清单中的两个官方服务，避免跟随重定向到别的主机。
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def table(filename):
    with (HERE / filename).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def select(args):
    if args.indices:
        return table("indices.tsv")
    # 多个二进制包可能共用一份源码。保留源码版本的 epoch。
    packages = {p["package"]: p for p in table("packages.tsv")}
    names = set(packages) if args.all else set(args.package)
    unknown = names - packages.keys()
    if unknown:
        raise ValueError("包名不在历史清单中 " + ", ".join(sorted(unknown)))
    needed = {(packages[n]["source"], packages[n]["source_version"]) for n in names}
    rows = [
        r for r in table("source-files.tsv") if (r["source"], r["version"]) in needed
    ]
    if needed != {
        (r["source"], r["version"]) for r in rows if r["url"].endswith(".dsc")
    }:
        raise ValueError("缺少源码描述文件")
    return rows


def validate(row):
    path = row["snapshot_url"].removeprefix(SNAPSHOT)
    if not row["snapshot_url"].startswith(SNAPSHOT) or any(
        not re.fullmatch(r"[a-zA-Z0-9._+~-]+", name)
        or name in {".", ".."}
        or name.endswith(".")
        for name in path.split("/")
    ):
        raise ValueError("非法 Ubuntu 文件地址")
    if "url" in row and row["url"] != ARCHIVE + path:
        raise ValueError("镜像和快照指向不同的文件")
    if (
        not re.fullmatch("[a-f0-9]{64}", row["sha256"])
        or not 0 < int(row["bytes"]) <= 2**30
    ):
        raise ValueError("文件摘要或长度有误")
    return Path(path)


def save(opener, url, dest, size, digest):
    tmp = None
    try:
        with opener.open(url, timeout=90) as response:
            if response.status != 200:
                raise ValueError("下载响应不完整")
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as out:
                tmp = Path(out.name)
                sha = hashlib.sha256()
                count = 0
                while chunk := response.read(BLOCK):
                    count += len(chunk)
                    if count > size:
                        raise ValueError("实际长度超过清单")
                    sha.update(chunk)
                    out.write(chunk)
                if count != size or sha.hexdigest() != digest:
                    raise ValueError("长度或 SHA-256 不匹配")
        # 同目录临时文件的硬链接仅在目标尚不存在时创建。
        os.link(tmp, dest)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def fetch(opener, row, root, path):
    dest = root / path
    if dest.is_symlink() or not dest.resolve().is_relative_to(root):
        raise ValueError("输出路径越界")
    digest, size = row["sha256"], int(row["bytes"])
    if dest.exists():
        if dest.is_file() and dest.stat().st_size == size:
            with dest.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == digest:
                    return
        raise ValueError("已有文件不匹配，请移开后重试")
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # 常规仓库会淘汰旧版本，快照按生成清单时的固定时间检索。
    urls = [row["url"]] if "url" in row else []
    urls.append(row["snapshot_url"])
    for url in urls:
        try:
            save(opener, url, dest, size, digest)
            return
        except (OSError, HTTPException, URLError, ValueError):
            if url == urls[-1]:
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--package", action="append", help="已安装的二进制包名，可重复指定"
    )
    mode.add_argument("--all", action="store_true", help="获取全部历史系统包源码")
    mode.add_argument(
        "--indices", action="store_true", help="获取用于核查的签名发布文件和软件包索引"
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="独立的本机目录，保留 Ubuntu 路径层级",
    )
    parser.add_argument("--list", action="store_true", help="只列出下载内容，不写文件")
    args = parser.parse_args()
    root = args.output.resolve()
    rows = select(args)
    objects = [(r, validate(r)) for r in rows]
    opener = build_opener(Direct())
    print(f"{len(rows)} 个文件，共 {sum(int(r['bytes']) for r in rows)} 字节")
    for row, path in objects:
        print(path, flush=True)
        if not args.list:
            fetch(opener, row, root, path)


if __name__ == "__main__":
    try:
        main()
    except (OSError, HTTPException, URLError, ValueError) as error:
        sys.exit(f"获取失败，已校验的文件保留，可直接重试。{error}")
