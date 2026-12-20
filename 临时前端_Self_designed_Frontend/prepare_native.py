"""仅供 Linux 原生开发使用。Docker 构建和运行均不经此处下载。"""

import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import BadZipFile, ZipFile

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from deploy.build.fetch import RELEASES, matches  # noqa: E402
from deploy.ocr.patch_jni import JARS  # noqa: E402

ENV = PROJECT / ".conda/envs/SCORES"
OMR = PROJECT / ".conda/tools/omr"
APP = OMR / "audiveris-5.11.0/opt/audiveris/lib/app"
DOLCE = PROJECT / "Transferring_谱互转/tools/dolce"
CACHE = PROJECT / "临时他人测试存放/验收/图片PDF识谱/工具包"


def check_ocr():
    """核对沙箱实际调用的 CLI 和 JavaCPP 归档，拒绝旧版或混装的库。"""
    cli = ENV / "bin/tesseract"
    if not cli.is_file() or not os.access(cli, os.X_OK):
        raise ValueError("缺少项目专用的 Tesseract 5.5.6，请参阅 deploy/ocr/README.md")
    env = {"PATH": f"{ENV}/bin:/usr/bin:/bin", "LANG": "C.UTF-8"}

    def output(*args):
        return subprocess.check_output(args, text=True, timeout=20, env=env)

    version = output(cli, "--version")
    linked = output("/usr/bin/ldd", cli)
    if (
        "tesseract 5.5.6" not in version.splitlines()
        or "leptonica-1.87.0" not in version.split()
        or "libopenjp" in linked
        or "not found" in linked
    ):
        raise ValueError("请使用 Tesseract 5.5.6 和关闭 OpenJPEG 的 Leptonica 1.87.0")
    if "eng" not in output(cli, "--list-langs").splitlines():
        raise ValueError("Tesseract 缺少英语数据，请按部署说明准备系统的 eng.traineddata")

    expected = {f"{base}-linux-x86_64.jar" for base in JARS}
    actual = {p.name for lib in ("tesseract", "leptonica") for p in APP.glob(f"{lib}-*-linux-*.jar")}
    if actual != expected:
        raise ValueError("请先准备已通过 deploy/ocr/patch_jni.py 更新的 Audiveris 5.11.0")
    for base, (soname, _, _) in JARS.items():
        # 文件名标识 JavaCPP 绑定版本。真正决定识别行为的是 JAR 内的共享库。
        lib = ENV / "lib" / soname
        resolved = [
            Path(line.split(" => ", 1)[1].rsplit(" (", 1)[0])
            for line in linked.splitlines()
            if line.strip().startswith(f"{soname} => ")
        ]
        if len(resolved) != 1 or not resolved[0].samefile(lib):
            raise ValueError(f"Tesseract 未加载项目内的 {soname}")
        entry = f"org/bytedeco/{base.split('-')[0]}/linux-x86_64/{soname}"
        with ZipFile(APP / f"{base}-linux-x86_64.jar") as jar:
            if jar.namelist().count(entry) != 1 or jar.read(entry) != lib.read_bytes():
                raise ValueError(f"Audiveris 内嵌的 {soname} 与项目 OCR 库不同，请重新应用补丁")


def package(stage, name, old_name):
    """可复用已验证的本地安装包。下载走独立目录，失败时不改历史缓存。"""
    cached = CACHE / old_name
    if matches(cached, RELEASES[name][1]):
        return cached
    subprocess.run(
        [sys.executable, "-IB", PROJECT / "deploy/build/fetch.py", name],
        cwd=stage,
        check=True,
    )
    return stage / name


def publish(source, dest, digest):
    """先校验再发布。硬链接的目标必须不存在，并发进程也不能覆盖已有文件。"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=dest.parent) as tmp:
        shutil.copyfileobj(source, tmp)
        tmp.flush()
        temp = Path(tmp.name)
        if not matches(temp, digest):
            raise ValueError(f"{dest.name} 文件摘要不匹配")
        temp.chmod(0o700 if dest.name == "dolce" else 0o600)
        try:
            os.link(temp, dest)
        except FileExistsError:
            if not matches(dest, digest):
                raise


def prepare():
    if platform.system() != "Linux" or platform.machine() != "x86_64" or sys.version_info[:2] != (3, 12):
        raise ValueError("原生开发环境需要 Linux x86_64 和 Python 3.12")
    check_ocr()
    versions = json.loads((DOLCE.parent / "versions.json").read_text(encoding="utf-8"))
    dolce_files = {
        PROJECT / item["path"]: item["sha256"]
        for item in versions["files"]
        if (PROJECT / item["path"]).parent == DOLCE and not item["path"].endswith("/README.md")
    }
    weights = {}
    for line in (PROJECT / "deploy/weights.sha256").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        weights[PROJECT / name] = digest
    if not matches(APP / "audiveris.jar", weights[APP / "audiveris.jar"]):
        raise ValueError("Audiveris 5.11.0 主程序缺失或摘要不符")
    dolce_files.update({p: sha for p, sha in weights.items() if p.parent == OMR / "models"})
    english = OMR / "tessdata/eng.traineddata"
    missing = {}
    for dest, digest in {**dolce_files, english: weights[english]}.items():
        if dest.resolve() != dest or dest.is_symlink():
            raise ValueError(f"拒绝通过符号链接写入 {dest.name}")
        if not dest.exists():
            missing[dest] = digest
        elif not matches(dest, digest):
            raise ValueError(f"保留本地文件 {dest.name}，其摘要与发布版不同，请先移出后再重试")
    if not missing:
        return

    with TemporaryDirectory(dir=OMR) as tmp:
        stage = Path(tmp)
        if english in missing:
            data = package(stage, "eng.traineddata", "eng-4.1.0.traineddata")
            with data.open("rb") as source:
                publish(source, english, missing.pop(english))
        if missing:
            base = f"dolce-cli-{versions['dolce']['version']}-linux-x64"
            archive = package(stage, "dolce.tar.gz", f"{base}.tar.gz")
            with tarfile.open(archive, "r:gz") as tar:
                # 仅从白名单中的普通文件读取数据，归档成员的路径和权限均不用于写盘。
                for dest, digest in missing.items():
                    name = "models/" + dest.name if dest.parent == OMR / "models" else dest.name
                    member = tar.getmember(f"{base}/{name}")
                    if not member.isfile() or not 0 < member.size <= 64 * 1024**2:
                        raise ValueError(f"Dolce 归档项异常 {name}")
                    with tar.extractfile(member) as source:
                        publish(source, dest, digest)


if __name__ == "__main__":
    try:
        prepare()
    except (OSError, ValueError, KeyError, BadZipFile, tarfile.TarError, subprocess.SubprocessError) as exc:
        sys.exit(f"原生环境准备失败。{exc}\n请按前端 README 准备开发环境，普通用户请使用 Docker Compose。")
