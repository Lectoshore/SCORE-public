"""维护者从 main 的提交生成三个独立部署分支，不切换正在服务的目录，也不推送。"""

import argparse
import os
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLATFORMS = {
    "windows": ("Windows", "start-windows.cmd", "在资源管理器中双击"),
    "macos": ("macOS", "start-macos.command", "在访达中双击"),
    "linux": ("Linux", "start-linux.sh", "在项目根目录运行 bash"),
}
ROOT_FILES = {
    ".dockerignore",
    ".gitignore",
    ".gitattributes",
    "Dockerfile",
    "compose.yaml",
    "README.md",
    "LICENSE",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "docs/score.svg",
    "environment.yml",
    "示例/D-G.123",
    "start-linux.sh",
    "start-windows.cmd",
    "start-macos.command",
}
FRONTEND = "临时前端_Self_designed_Frontend/"
ENGINE = "Transferring_谱互转/"
FOLDERS = (
    "deploy/",
    FRONTEND,
    ENGINE,
    "ABC与MIDI互转基线_abc-midi-baseline/",
)


def git(*cmd, data=None, index=None):
    env = os.environ.copy()
    if index:
        env["GIT_INDEX_FILE"] = str(index)
    return subprocess.run(
        ["git", *cmd], cwd=ROOT, env=env, input=data, stdout=subprocess.PIPE, check=True
    ).stdout


def safe_entries(commit):
    # Git 树已经是第一层筛选，再丢弃原生环境及历史实验路径。只保留普通文件。
    entries = []
    seen = set()
    for record in git("ls-tree", "-rz", commit).split(b"\0"):
        if not record:
            continue
        meta, raw = record.split(b"\t", 1)
        name = raw.decode()
        if name not in ROOT_FILES and not name.startswith(FOLDERS):
            continue
        if name.endswith("/tools/midi-baseline"):
            continue
        if meta.split()[0] not in (b"100644", b"100755"):
            raise ValueError(name)
        if re.search(
            r"(^|/)(?:\.env|.*\.key|gold-tonality.json|__pycache__|临时他人测试存放|masters|sources|baseline)(/|$)",
            name,
            re.I,
        ):
            raise ValueError(name)
        # 构建产物和模型由使用者本地获取，阻止原生开发环境误入部署分支。
        if (
            name.startswith("deploy/runtime/")
            or (
                name.startswith(ENGINE + "tools/dolce/")
                and name != ENGINE + "tools/dolce/README.md"
            )
            or name.lower().endswith(
                (".so", ".otf", ".ttf", ".onnx", ".tar.gz", ".deb", ".traineddata", ".jar")
            )
        ):
            raise ValueError(name)
        key = unicodedata.normalize("NFC", name).casefold()
        if key in seen or len(name) > 180 or re.search(r'[<>:"\\|?*]', name):
            raise ValueError(name)
        for part in name.split("/"):
            if part.endswith((".", " ")) or re.fullmatch(
                r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", part, re.I
            ):
                raise ValueError(name)
        seen.add(key)
        entries.append(record + b"\0")
    # 打包前同时核对本地工作台、离线转换和自检入口，避免只发布部分组件。
    required = ROOT_FILES | {
        FRONTEND + "index.html",
        FRONTEND + "assets/site.css",
        FRONTEND + "assets/studio.js",
        FRONTEND + "assets/edit.js",
        FRONTEND + "server.py",
        FRONTEND + "compose_worker.py",
        "deploy/smoke.py",
        "deploy/build/requirements.txt",
        "deploy/build/debian.txt",
        "deploy/build/fetch.py",
        "deploy/ocr/build.sh",
        "deploy/ocr/compile.sh",
        "deploy/ocr/fetch.py",
        "deploy/ocr/patch_jni.py",
        "deploy/licenses/apps/README.md",
        "deploy/licenses/apps/SHA256SUMS",
        "deploy/weights.sha256",
        ENGINE + "convert_score.py",
        ENGINE + "tools/versions.json",
    }
    for name in sorted(required):
        if name.casefold() not in seen:
            raise ValueError(f"缺少部署文件 {name}")
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="已审查的 main 提交")
    parser.add_argument(
        "--create", action="store_true", help="更新本地分支，默认只检查"
    )
    args = parser.parse_args()
    src = git("rev-parse", "--verify", args.source + "^{commit}").decode().strip()
    records = safe_entries(src)
    template = git("show", src + ":README.md").decode()
    area = ROOT / "临时他人测试存放/验收"
    area.mkdir(exist_ok=True, parents=True)
    actions = []
    with tempfile.TemporaryDirectory(dir=area, prefix="分支索引-") as folder:
        index = Path(folder) / "index"
        for branch, (name, launcher, verb) in PLATFORMS.items():
            # 初次发布不继承开发分支历史。以后只将同平台的前一版本作为父提交。
            ref = "refs/heads/codex/" + branch
            parent = git("for-each-ref", "--format=%(objectname)", ref).decode().strip()
            if parent and git("ls-tree", parent, ".conda", "临时他人测试存放"):
                raise ValueError("该分支含历史开发数据，请单独审查。")
            keep = {launcher}
            if branch == "macos":
                keep.add("start-linux.sh")
            data = b"".join(
                row
                for row in records
                if not row.split(b"\t", 1)[1].startswith(b"start-")
                or row.split(b"\t", 1)[1][:-1].decode() in keep
            )
            git("read-tree", "--empty", index=index)
            git("update-index", "-z", "--index-info", index=index, data=data)
            hint = f"> **{name} 部署分支**　先启动 Docker，{verb} `{launcher}`。也可以用 `docker compose up -d --build --wait`。\n\n"
            content = template.replace("## 一键启动", hint + "## 一键启动", 1)
            if branch == "linux":
                content = content.replace(
                    "运行 bash `start-linux.sh`", "运行 `bash start-linux.sh`"
                )
            blob = (
                git("hash-object", "-w", "--stdin", data=content.encode())
                .decode()
                .strip()
            )
            git("update-index", "--cacheinfo", f"100644,{blob},README.md", index=index)
            tree = git("write-tree", index=index).decode().strip()
            if parent and git("rev-parse", parent + "^{tree}").decode().strip() == tree:
                print(ref, "内容已一致")
                continue
            print(ref, tree)
            if args.create:
                parents = ["-p", parent] if parent else []
                commit = (
                    git(
                        "commit-tree",
                        tree,
                        *parents,
                        "-m",
                        f"发布 {name} 一键部署，来源 {src[:12]}",
                    )
                    .decode()
                    .strip()
                )
                actions.append(f"update {ref} {commit} {parent or '0' * 40}\n")
    if actions:
        git("update-ref", "--stdin", data="".join(actions).encode())


if __name__ == "__main__":
    main()
