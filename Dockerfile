# 首次构建从官方源获取运行依赖。运行时只有本机工作台监听端口。
FROM python:3.12.16-slim-trixie@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS base
ENV LANG=C.UTF-8 PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources && \
    printf '%s\n' 'Acquire::Retries "4";' 'Acquire::https::Timeout "90";' 'APT::Update::Error-Mode "any";' >/etc/apt/apt.conf.d/80scores

FROM base AS dependencies
COPY deploy/build/debian.txt /tmp/debian.txt
RUN apt-get update && DEBIAN_FRONTEND=noninteractive xargs -a /tmp/debian.txt apt-get install -y --no-install-recommends && \
    rm -rf /var/lib/apt/lists/* /tmp/debian.txt && \
    test ! -e /usr/bin/tesseract && test -s /usr/share/tesseract-ocr/5/tessdata/eng.traineddata

FROM base AS compiler
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    cmake g++ make libpng-dev zlib1g-dev xz-utils && rm -rf /var/lib/apt/lists/*

FROM base AS python-deps
COPY deploy/build/requirements.txt /tmp/requirements.txt
RUN python -m venv --without-pip /opt/scores/.conda/envs/SCORES && \
    python -m pip --python /opt/scores/.conda/envs/SCORES install --only-binary=:all: --require-hashes \
      --retries 5 --timeout 120 --disable-pip-version-check --no-cache-dir -r /tmp/requirements.txt && \
    python -m pip --python /opt/scores/.conda/envs/SCORES check

FROM base AS music-apps
WORKDIR /downloads
COPY deploy/build/fetch.py ./
RUN python fetch.py MuseScore.AppImage
RUN python fetch.py audiveris.deb
RUN python fetch.py dolce.tar.gz eng.traineddata
# 解包阶段断网。使用发行版的 Xvfb，不执行 deb 的维护脚本。
RUN --network=none set -eu; \
    mkdir -p /out/musescore-4.6.5 /out/omr/tessdata /dolce; \
    chmod +x MuseScore.AppImage; ./MuseScore.AppImage --appimage-extract >/dev/null; \
    mv squashfs-root /out/musescore-4.6.5/; \
    dpkg-deb -x audiveris.deb /out/omr/audiveris-5.11.0; \
    tar -xzf dolce.tar.gz --no-same-owner --strip-components=1 -C /dolce; \
    mv /dolce/models /out/omr/; mv eng.traineddata /out/omr/tessdata/; \
    chmod -R a+rX,go-w /out /dolce; chmod 755 /dolce/dolce

FROM compiler AS xml
WORKDIR /xml
COPY deploy/build/fetch.py ./
RUN python fetch.py libxml2.tar.xz
RUN --network=none tar -xJf libxml2.tar.xz && \
    cmake -S libxml2-2.15.4 -B build -DBUILD_SHARED_LIBS=OFF -DLIBXML2_WITH_TESTS=OFF \
      -DLIBXML2_WITH_PYTHON=OFF -DCMAKE_BUILD_TYPE=Release && \
    cmake --build build --target xmllint --parallel 2 && build/xmllint --version

FROM compiler AS ocr-builder
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    libjpeg62-turbo-dev libtiff-dev && rm -rf /var/lib/apt/lists/*

FROM ocr-builder AS ocr
WORKDIR /opt/build-ocr
COPY deploy/ocr/build.sh deploy/ocr/compile.sh deploy/ocr/fetch.py ./
RUN sh build.sh

# JavaCPP 自带一份原生库，必须同 CLI 一起更新。只把处理后的文件复制到运行镜像。
FROM music-apps AS patched-apps
COPY --from=ocr /opt/scores-ocr/ /opt/scores-ocr/
COPY deploy/ocr/patch_jni.py ./
RUN --network=none python patch_jni.py /out/omr/audiveris-5.11.0/opt/audiveris/lib/app /opt/scores-ocr

FROM dependencies AS runtime
ENV PATH=/opt/scores/.conda/envs/SCORES/bin:/opt/scores-ocr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    TZ=Asia/Shanghai QT_QUICK_BACKEND=software QT_OPENGL=software OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    SCORES_DOLCE_RUNTIME=/opt/scores/.conda/tools/dolce-runtime
WORKDIR /opt/scores
COPY --from=python-deps /opt/scores/.conda/envs/ .conda/envs/
COPY --from=xml /xml/build/xmllint .conda/envs/SCORES/bin/xmllint
COPY --from=ocr /opt/scores-ocr/ /opt/scores-ocr/
COPY --from=patched-apps /out/ .conda/tools/
COPY --from=patched-apps /dolce/ Transferring_谱互转/tools/dolce/
COPY deploy/weights.sha256 deploy/weights.sha256
# 限制子进程的 PATH 时也能使用同一版 OCR，原生工具使用容器内的系统动态库。
RUN --network=none set -eu; \
    install -Dm0644 /opt/scores-ocr/share/tessdata/configs/tsv /usr/share/tesseract-ocr/5/tessdata/configs/tsv; \
    install -d /usr/local/share/fonts/scores; \
    for font in Bravura BravuraText; do \
      ln -s "$PWD/Transferring_谱互转/tools/dolce/$font.otf" /usr/local/share/fonts/scores/; done; \
    fc-cache /usr/local/share/fonts/scores; test "$(fc-match -f '%{family}' Bravura)" = Bravura; \
    ln -s /opt/scores-ocr/bin/tesseract .conda/envs/SCORES/bin/tesseract; \
    mkdir -p .conda/tools/musescore-4.6.5/x11/usr/bin .conda/tools/dolce-runtime; \
    ln -s /usr/bin/xvfb-run .conda/tools/musescore-4.6.5/x11/usr/bin/xvfb-run; \
    for f in ld-linux-x86-64.so.2 libc.so.6 libm.so.6 libgcc_s.so.1 libstdc++.so.6; do \
      ln -s /usr/lib/x86_64-linux-gnu/$f .conda/tools/dolce-runtime/$f; done; \
    rm -rf /usr/local/lib/python3.12/ensurepip /usr/local/lib/python3.12/site-packages/pip /usr/local/bin/pip*; \
    echo 'scores:x:10001:10001:SCORES:/tmp:/bin/false' >> /etc/passwd; \
    echo 'scores:x:10001:' >> /etc/group; \
    install -o 10001 -g 10001 -m 0700 -d /exchange 临时他人测试存放; \
    python -B -c 'import cv2, flask, mido, numpy, PIL, verovio, waitress'; \
    for cmd in tesseract pdftoppm pdftotext pdfimages pdftocairo pdfinfo xmllint xauth mcookie midi2abc; do command -v "$cmd"; done
RUN --network=none sha256sum -c deploy/weights.sha256 && tesseract --list-langs | grep -x eng && \
    python -B -c "import ctypes; ctypes.CDLL('libgtk-3.so.0')" && \
    .conda/tools/omr/audiveris-5.11.0/opt/audiveris/lib/runtime/bin/java -version

FROM runtime
COPY Transferring_谱互转/ Transferring_谱互转/
COPY ABC与MIDI互转基线_abc-midi-baseline/ ABC与MIDI互转基线_abc-midi-baseline/
COPY 示例/ 示例/
COPY 临时前端_Self_designed_Frontend/ 临时前端_Self_designed_Frontend/
COPY deploy/smoke.py deploy/smoke.py
COPY deploy/licenses/ deploy/licenses/
# 在镜像内重建软链接和执行权限，兼容 Windows Git 检出。
RUN --network=none set -eu; (cd deploy/licenses/apps && sha256sum -c --quiet SHA256SUMS); tools=Transferring_谱互转/tools; \
    chmod -R a+rX,go-w 临时前端_Self_designed_Frontend Transferring_谱互转 ABC与MIDI互转基线_abc-midi-baseline 示例 deploy; \
    chmod 755 "$tools/dolce/dolce" 临时前端_Self_designed_Frontend/*.sh; \
    ln -s ../../ABC与MIDI互转基线_abc-midi-baseline/实验_midi2abc工具族_20261021/脚本_工具族驱动_20261021_scripts "$tools/midi-baseline"; \
    test -f "$tools/midi-baseline/toolabc_driver_20261021.py"; \
    test ! -e "$tools/gold-tonality.json"
USER 10001:10001
ENV HOME=/tmp
RUN --network=none test -r 临时前端_Self_designed_Frontend/assets/studio.js && bash 临时前端_Self_designed_Frontend/prepare.sh && \
    python -B 临时前端_Self_designed_Frontend/test_api.py -q && python -B 临时前端_Self_designed_Frontend/test_compose_worker.py -q
# 镜像里也保留自研许可和上游致谢，方便离线部署者核对。
COPY --chmod=0644 LICENSE README.md SECURITY.md ./
CMD ["python", "-B", "-u", "临时前端_Self_designed_Frontend/server.py", "--host", "0.0.0.0", "--port", "18889"]
