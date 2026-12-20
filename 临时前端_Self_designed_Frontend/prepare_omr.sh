#!/usr/bin/env bash
set -euo pipefail
umask 077
project=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
cd -- "$project"
prefix=.conda/envs/SCORES
tools=.conda/tools
runtime="$tools/dolce-runtime"
dolce=Transferring_谱互转/tools/dolce
muse="$tools/musescore-4.6.5"

# Dockerfile 在断网阶段执行此脚本。镜像内缺件只能重新构建，不能转入原生下载。
# 仅运行镜像会省略下载脚本，避免在同名目录检出的原生项目跳过 OCR 安全检查。
if [[ "$project" == /opt/scores && ! -f deploy/build/fetch.py ]]; then
    hint="请重新构建 Docker Compose 镜像。"
    sha256sum -c --quiet deploy/weights.sha256 || { echo "$hint" >&2; exit 1; }
    for file in "$dolce"/{Bravura.otf,BravuraText.otf,libpdfium.so}; do
        [[ -s "$file" ]] || { echo "缺少 $file。$hint" >&2; exit 1; }
    done
else
    hint="Linux 原生开发请按前端 README 准备环境，普通用户请使用 Docker Compose。"
    [[ -x "$prefix/bin/python" ]] || { echo "缺少项目 Python 3.12。$hint" >&2; exit 1; }
    "$prefix/bin/python" -IB 临时前端_Self_designed_Frontend/prepare_native.py
fi

for file in "$prefix"/bin/{python,xmllint,tesseract} "$dolce/dolce" \
            "$runtime/ld-linux-x86-64.so.2" "$muse"/{squashfs-root/AppRun,x11/usr/bin/xvfb-run} \
            "$tools/omr/audiveris-5.11.0/opt/audiveris/lib/runtime/bin/java"; do
    [[ -x "$file" ]] || { echo "文件缺失或不可执行 $file。$hint" >&2; exit 1; }
done
# 与转换程序使用相同的动态加载器和搜索路径，提前报告缺库和 ABI 错误。
for file in dolce libpdfium.so; do
    "$runtime/ld-linux-x86-64.so.2" --library-path "$runtime:$dolce" \
        --list "$dolce/$file" >/dev/null || { echo "$hint" >&2; exit 1; }
done
