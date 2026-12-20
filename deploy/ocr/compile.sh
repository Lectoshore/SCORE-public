#!/bin/sh
# 独立编译阶段使用。只写构建目录和指定的安装前缀，不从主机继承库路径。
set -eu
: "${OCR_PREFIX:=/opt/scores-ocr}"
: "${OCR_JOBS:=2}"
case "$OCR_PREFIX" in /*) ;; *) exit 1 ;; esac
case "$OCR_JOBS" in ''|0*|*[!0-9]*) exit 1 ;; esac
export LC_ALL=C
# Linux 桌面、服务器和 macOS 模拟器共用 x86-64 基线，禁止针对编译机器调优。
build_ocr() {
    name=$1
    shift
    cmake -S "$name" -B "build/$name" \
        -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON \
        -DCMAKE_INSTALL_PREFIX="$OCR_PREFIX" -DCMAKE_INSTALL_LIBDIR=lib \
        -DCMAKE_PREFIX_PATH="$OCR_PREFIX" \
        -DCMAKE_INSTALL_RPATH='$ORIGIN/../lib' \
        -DCMAKE_C_FLAGS_RELEASE='-O2 -DNDEBUG -fstack-protector-strong -D_FORTIFY_SOURCE=2' \
        -DCMAKE_CXX_FLAGS_RELEASE='-O2 -DNDEBUG -fstack-protector-strong -D_FORTIFY_SOURCE=2' \
        -DCMAKE_SHARED_LINKER_FLAGS='-Wl,-z,relro,-z,now' \
        -DCMAKE_EXE_LINKER_FLAGS='-Wl,-z,relro,-z,now' "$@"
    cmake --build "build/$name" --parallel "$OCR_JOBS"
    cmake --install "build/$name" --strip
}
# 转谱程序先统一渲染成 PNG。禁用 JPEG 2000，避免将其解码路径编入此库。
build_ocr leptonica-1.87.0 -DSTRICT_CONF=ON -DENABLE_OPENJPEG=OFF \
    -DENABLE_PNG=ON -DENABLE_ZLIB=ON -DENABLE_WEBP=OFF -DENABLE_JPEG=ON \
    -DENABLE_TIFF=ON -DENABLE_GIF=OFF -DBUILD_PROG=OFF
build_ocr tesseract-5.5.6 -DENABLE_NATIVE=OFF -DENABLE_CCACHE=OFF \
    -DBUILD_TRAINING_TOOLS=OFF -DDISABLE_TIFF=ON -DDISABLE_ARCHIVE=ON \
    -DDISABLE_CURL=ON -DOPENMP_BUILD=OFF -DBUILD_TESTS=OFF \
    -DTESSDATA_PREFIX=/usr/share/tesseract-ocr/5
