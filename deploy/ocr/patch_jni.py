"""为已验证的 Audiveris 5.11.0 镜像副本替换 JavaCPP 依赖的本地 OCR 库。"""

import argparse
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

# 这里的版本号标识 JavaCPP 绑定。绑定类及 libjni*.so 保持上游原样。
JARS = {
    "leptonica-1.87.0-1.5.13": (
        "libleptonica.so.6",
        "338fdd1de01c20a86f0d989415c4161bbb4e95cd813a1b9ad46c7e14dd2978c2",
        "44f7f7ff4c565655627098a0b1057848a5ecc8efdc6ee614f770000b54ae26f8",
    ),
    "tesseract-5.5.2-1.5.13": (
        "libtesseract.so.5.5",
        "4920a813945512052e2a210b7168a8259e2d6020619c0a23457f59bbb1be2a5e",
        "b866de92ccdbc1baa6c817942a9023b67e333b1f9da0904f3707dc46fce9af94",
    ),
}


def replace_native_libraries(app: Path, prefix: Path):
    expected = {}
    for base, (_, x86, arm) in JARS.items():
        expected[app / f"{base}-linux-x86_64.jar"] = x86
        expected[app / f"{base}-linux-arm64.jar"] = arm
    found = {
        jar
        for pattern in ("tesseract-*-linux-*.jar", "leptonica-*-linux-*.jar")
        for jar in app.glob(pattern)
    }
    if found != expected.keys():
        raise ValueError("Audiveris 的 JavaCPP 清单已变更，请重新核验 ABI 和归档版本")
    for jar, digest in expected.items():
        if jar.is_symlink() or hashlib.sha256(jar.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Audiveris 原始库校验失败 {jar.name}")
    with TemporaryDirectory(dir=app) as tmp:
        for base, (soname, _, _) in JARS.items():
            jar = app / f"{base}-linux-x86_64.jar"
            lib = base.split("-")[0]
            entry = f"org/bytedeco/{lib}/linux-x86_64/{soname}"
            data = (prefix / "lib" / soname).read_bytes()
            target = Path(tmp) / jar.name
            with ZipFile(jar) as src, ZipFile(target, "x", ZIP_DEFLATED) as dst:
                if src.namelist().count(entry) != 1:
                    raise ValueError(f"归档缺少唯一的 {entry}")
                for info in src.infolist():
                    buf = data if info.filename == entry else src.read(info)
                    dst.writestr(info, buf)
            with ZipFile(target) as check:
                if check.testzip() is not None or check.read(entry) != data:
                    raise ValueError(f"替换后的库校验失败 {jar.name}")
            target.chmod(0o644)
        # 此镜像固定为 linux/amd64，去掉上游另附的 ARM64 本地实现。
        for jar in expected:
            if jar.name.endswith("-arm64.jar"):
                jar.unlink()
            else:
                (Path(tmp) / jar.name).replace(jar)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("prefix", type=Path)
    args = parser.parse_args()
    replace_native_libraries(args.app, args.prefix)
