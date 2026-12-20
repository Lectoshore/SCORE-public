# 乐谱应用、模型与谱源的许可资料

[项目说明](../../../README.md) · [组件和哈希](components.tsv) · [许可原件和来源](licenses.tsv)

SCORES 自研部分使用 [Apache-2.0](../../../LICENSE)。本目录收录上游作者的声明和来源，第三方内容分别遵循原有条款。首次构建从上游获取所需软件，用户在自己的机器上组装运行环境。下列原始安装包、音源、模型、动态库和字体无需随 Git 仓库分发。

两个 TSV 都有四列，依次记录名称、SHA-256、上游网址和文件在包中的位置。`-` 表示摘要针对下载文件本身。部分文件有两条记录，方便核对不同上游的副本。组件表同时收录用于比对的参考文件，实际下载清单以构建脚本为准。原始许可文件保留上游空白和编码，PDFium 中的 `freetype.txt` 使用 ISO-8859-1。

## 五线谱排版和识读

| 上游 | 许可与具体来源 |
| --- | --- |
| [MuseScore Studio 4.6.5](https://github.com/musescore/MuseScore/releases/tag/v4.6.5) | [GPL v3 与字体例外](MuseScore.txt) · [对应版本源码及构建文件](https://github.com/musescore/MuseScore/tree/653f38d8ea80ebd2b084c2b5e5521a32b00983c7) · [MS Basic 音源的单独署名](MS-Basic.txt) |
| [Audiveris 5.11.0](https://github.com/Audiveris/audiveris/releases/tag/5.11.0) | [AGPL v3](Audiveris.txt) · [安装包版权声明](Audiveris-package.txt) · [对应版本源码及 Gradle 构建文件](https://github.com/Audiveris/audiveris/tree/9e1e55cd2746037d059345881c53e6a6754bffbd) |
| [Verovio 6.4.1](https://pypi.org/project/verovio/6.4.1/) | [LGPL v3](Verovio-lgpl.txt) 及 [GPL v3](Verovio-license.txt) · [对应版本源码](https://github.com/rism-digital/verovio/tree/fbe8f4695ab0a123cb096e0cf92354b44f7a2fb8) |

- MuseScore 的 [instruments.xml](https://github.com/musescore/MuseScore/blob/653f38d8ea80ebd2b084c2b5e5521a32b00983c7/share/instruments/instruments.xml) 为[本项目乐器参数表](../../../Transferring_谱互转/references/instruments.json)提供参考。表内只摘录五种乐器的谱号、音域和移调参数。上游音源与音源署名位于 AppImage 的 `share/mscore4portable-4.6/sound/`。
- Audiveris 的符号分类器在 `audiveris.jar!/res/basic-classifier.zip`，与[该版源码树中的模型](https://github.com/Audiveris/audiveris/blob/9e1e55cd2746037d059345881c53e6a6754bffbd/app/res/basic-classifier.zip)逐字节一致。JAR 和 Java 运行时另含各自的 `META-INF/` 和 `legal/` 声明。组件表中的包和 JAR 摘要对应上游输入。JavaCPP 本机库的替换及识谱依赖见 [OCR 构建说明](../../ocr/README.md)。

## 简谱转换和图像识读

- [Dolce CLI 0.9.0](https://github.com/lodebar2026/dolce/releases/tag/v0.9.0) 使用 [MIT](Dolce.txt)。[源代码与构建脚本](https://github.com/lodebar2026/dolce/tree/6d500ed5742801216f2a7689b762b5b46d7136a4) 中的 [pack-cli.mjs](https://github.com/lodebar2026/dolce/blob/6d500ed5742801216f2a7689b762b5b46d7136a4/scripts/pack-cli.mjs) 说明 Linux 包如何组合识谱工具、PDFium、两份字体和 OCR 文件。
- [Bravura 1.37](https://github.com/steinbergmedia/bravura/tree/217d38ca7d51731dd97f26ad1159fd45bc7fbe3d) 原版字体与 Dolce 随包的 `Bravura.otf` 一致。这里保留 [Steinberg 发布版 OFL 1.1](Bravura-1.37.txt) 和 [字体内部版权声明](Bravura-embedded.txt)，后者从 OpenType 名称表第 13 项按 UTF-8 导出。`BravuraText.otf` 是 Dolce 提供的和弦记号字形子集。OFL 有保留字体名称条款，再分发该子集前需单独确认命名与授权。
- [PDFium 151.0.7881.0](https://github.com/bblanchon/pdfium-binaries/releases/tag/chromium/7881) 的 Linux x64 包与 Dolce 的 `libpdfium.so` 摘要一致。[分发工具许可](pdfium/LICENSE.txt)、[PDFium 许可](pdfium/licenses/pdfium.txt)与[配套组件声明](pdfium/licenses/)均来自该压缩包。可查阅 [Chromium 7881 对应源码](https://pdfium.googlesource.com/pdfium/+/refs/heads/chromium/7881/)。
- [ONNX Runtime 1.31.0](https://github.com/microsoft/onnxruntime/tree/402979ac1bef89dcd55add41eaa7277c407599eb) 的 [MIT](ONNXRuntime-v1.31.0.txt) 和 [第三方声明](ONNXRuntime-v1.31.0-ThirdPartyNotices.txt)分别保留。Dolce 的 [Cargo.lock](https://github.com/lodebar2026/dolce/blob/6d500ed5742801216f2a7689b762b5b46d7136a4/crates/Cargo.lock) 固定 `ort-sys 2.0.0-rc.14`，该绑定的 [MIT](ort-sys-LICENSE-MIT.txt) 与 [Apache-2.0](ort-sys-LICENSE-APACHE.txt) 见原包。

### 模型与字典

Dolce 的两个 ONNX 模型和字典分别对应 [public/redist/ocr](https://github.com/lodebar2026/dolce/tree/6d500ed5742801216f2a7689b762b5b46d7136a4/public/redist/ocr) 中的三个对象。检测用 PP-OCRv4，识别用 PP-OCRv6 Small。字典与 [PaddleOCR 源文件](https://github.com/PaddlePaddle/PaddleOCR/blob/b03f46425e8ff4442b268ce449e3eef758146cd4/ppocr/utils/dict/ppocrv6_dict.txt) 相符。[上游致谢](https://github.com/lodebar2026/dolce/blob/6d500ed5742801216f2a7689b762b5b46d7136a4/README.md#致谢) 标注 PaddleOCR 采用 [Apache-2.0](PaddleOCR.txt)。模型由用户端从上游发行包获取，未在此另行授权转换后的权重。

两套英语识读数据分别对应 [tessdata 4.1.0](https://github.com/tesseract-ocr/tessdata/tree/4767ea922bcc460e70b87b1d303ebdfed0897da8) 的 [Apache-2.0](Tessdata.txt) 与 [tessdata_fast 4.1.0](https://github.com/tesseract-ocr/tessdata_fast/tree/65727574dfcd264acbb0c3e07860e4e9e9b22185) 的 [Apache-2.0](Tessdata-Fast.txt)。核对时需区分文件路径和摘要，即使文件名同为 `eng.traineddata`。

## 随源码提供的材料

- [ABC 脚本](../../../Transferring_谱互转/tools/abc/) 保留 Willem G. Vree 等的版权、贡献者及许可头。两份转换脚本声明 LGPL，未在许可头指定版本。附 [LGPL 2.1](ABC-LGPL21.txt) 和 [LGPL 3](Verovio-lgpl.txt) 供核对。Paul T. McGuire 的 pyparsing 保留文件头的 MIT 条款。
- [MusicXML 4.0 模式文件](../../../Transferring_谱互转/tools/musicxml4/) 中三个 XSD 与 [W3C 发布版](https://github.com/w3c/musicxml/tree/v4.0/schema) 一致，保留原始权利声明。参见 [W3C 社区最终规范协议](https://www.w3.org/community/about/agreements/final/)。
- [OpenScore Lieder Corpus](https://github.com/OpenScore/Lieder/tree/38c5db510224d9facdc4b08d741fc788cfb58ea8) 的两份转录谱使用 [CC0](OpenScore-CC0.txt)。[谱源清单](../../../Transferring_谱互转/references/published.json) 记录原页、文件与校验值。

## 如何核对和再分发

在本目录运行 `sha256sum -c SHA256SUMS` 可核对本地许可材料。若要把自己构建的镜像、软件包、字体或模型提供给他人，请逐项核实实际包含的版本和授权，保留适用的版权、许可与声明。对适用 GPL、LGPL 或 AGPL 的组件，还需按所选分发方式提供相应源码、修改和构建材料，核对重新链接及网络使用等适用条款。上述上游链接用于追溯版本，无法代替分发方应履行的义务。
