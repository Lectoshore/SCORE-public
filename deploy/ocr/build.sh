#!/bin/sh
# 在独立镜像阶段编译，只复制应用实际使用的程序、动态库、配置和许可。
set -eu
cd "$(dirname "$0")"
export OCR_PREFIX="$PWD/install"
output=${OCR_OUTPUT:-/opt/scores-ocr}
python3 -B fetch.py
sh compile.sh
# Leptonica 的 TIFF 支持同时依赖 JPEG。缺少任一依赖都会退化为占位函数。
config=build/leptonica-1.87.0/src/config_auto.h
for feature in PNG TIFF JPEG; do
    grep -Fxq "#define HAVE_LIB$feature 1" "$config"
done
grep -Fxq '/* #undef HAVE_LIBJP2K */' "$config"
install -Dm0755 install/bin/tesseract "$output/bin/tesseract"
for soname in libleptonica.so.6 libtesseract.so.5.5; do
    install -Dm0644 "install/lib/$soname" "$output/lib/$soname"
done
install -Dm0644 install/share/tessdata/configs/tsv "$output/share/tessdata/configs/tsv"
install -Dm0644 leptonica-1.87.0/leptonica-license.txt "$output/share/licenses/leptonica/LICENSE"
for notice in LICENSE AUTHORS; do
    install -Dm0644 "tesseract-5.5.6/$notice" "$output/share/licenses/tesseract/$notice"
done
"$output/bin/tesseract" --version > versions.txt
cat versions.txt
grep -Fxq 'tesseract 5.5.6' versions.txt
grep -Fq 'leptonica-1.87.0' versions.txt
ldd "$output/bin/tesseract" > linked-libs.txt
if grep -E 'libopenjp|not found' linked-libs.txt; then
    echo 'OCR 原生库链接不符合预期' >&2
    exit 1
fi
