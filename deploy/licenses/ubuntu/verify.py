"""用 Ubuntu 归档签名与快照中的二进制包、源码包索引交叉验证历史清单。"""

import argparse
import hashlib
import lzma
import re
import subprocess
import sys
from pathlib import Path

from fetch import ARCHIVE, table, validate

SIGNER = "F6ECB3762474EDA9D21B7022871920D1991BC93C"
SUITES = ("noble", "noble-security", "noble-updates")


def authenticate(release, keyring):
    result = subprocess.run(
        ["gpgv", "--status-fd", "1", "--keyring", str(keyring), str(release)],
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    text = release.read_text(encoding="utf-8")
    if (
        f"[GNUPG:] VALIDSIG {SIGNER} " not in result.stdout
        or f"\nSuite: {release.parent.name}\n" not in text
    ):
        raise ValueError("签名或发行版不符合预期")
    return {
        file: (digest, int(size))
        for digest, size, file in re.findall(
            r"^ ([a-f0-9]{64}) +(\d+) (\S+)$", text, re.MULTILINE
        )
    }


def records(index, wanted):
    # 按段处理，只保留本次使用的包，避免一次读入完整 universe 索引。
    with lzma.open(index, "rt", encoding="utf-8") as stream:
        lines = []
        for line in stream:
            if line != "\n":
                lines.append(line)
            elif lines:
                name = lines[0].removeprefix("Package: ").strip()
                if name in wanted:
                    record = "".join(lines)
                    fields = dict(
                        re.findall(r"^([a-zA-Z0-9-]+): (.*)$", record, re.MULTILINE)
                    )
                    yield name, fields, record
                lines = []
        if lines:
            raise ValueError(f"索引末尾缺少记录分隔符 {index.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="fetch.py --indices 使用的输出目录")
    parser.add_argument(
        "--keyring",
        type=Path,
        default=Path("/usr/share/keyrings/ubuntu-archive-keyring.gpg"),
    )
    args = parser.parse_args()
    packages = table("packages.tsv")
    binaries = {
        (p["package"], p["version"], p["architecture"]): (
            p["source"],
            p["source_version"],
        )
        for p in packages
    }
    names = {p[0] for p in binaries}
    sources = {s[0] for s in binaries.values()}
    links = {p["dsc_url"] for p in packages}
    rows = table("source-files.tsv")
    expected = {
        (r["source"], r["version"], r["url"], r["sha256"], int(r["bytes"]))
        for r in rows
    }
    for r in rows:
        validate(r)
    if (
        len(expected) != len(rows)
        or len(binaries) != len(packages)
        or links != {r["url"] for r in rows if r["url"].endswith(".dsc")}
    ):
        raise ValueError("清单出现重复记录或缺少源码描述文件")
    found = {}
    actual = set()
    for suite in SUITES:
        root = args.output / "dists" / suite
        hashes = authenticate(root / "InRelease", args.keyring.resolve())
        for component in ("main", "universe"):
            for target in ("binary-amd64/Packages.xz", "source/Sources.xz"):
                key = f"{component}/{target}"
                file = root / key
                with file.open("rb") as stream:
                    if (
                        hashlib.file_digest(stream, "sha256").hexdigest(),
                        file.stat().st_size,
                    ) != hashes[key]:
                        raise ValueError(f"{key} 与签名清单不符")
            for name, fields, _ in records(
                root / component / "binary-amd64/Packages.xz", names
            ):
                key = (name, fields["Version"], fields["Architecture"])
                if key not in binaries:
                    continue
                base, _, version = fields.get("Source", name).partition(" ")
                found[key] = (base, version.strip("()") or key[1])
            for name, fields, record in records(
                root / component / "source/Sources.xz", sources
            ):
                key = (name, fields["Version"])
                if key not in binaries.values():
                    continue
                for digest, size, file in re.findall(
                    r"^ ([a-f0-9]{64}) +(\d+) (\S+)$", record, re.MULTILINE
                ):
                    url = ARCHIVE + fields["Directory"] + "/" + file
                    actual.add((*key, url, digest, int(size)))
    if found != binaries or expected != actual:
        raise ValueError("二进制包对应的源码版本、网址、文件长度或摘要不匹配")
    print(
        f"已核对 {len(found)} 个二进制包、{len(set(found.values()))} 个源码版本与 {len(actual)} 项下载记录。"
    )


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as error:
        sys.exit(f"核对失败。{error}")
