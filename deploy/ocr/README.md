# OCR 构建与复核

在项目根目录照常使用 Docker Compose。首次构建需要访问 Debian、GitHub 和 GitHub 的源码下载服务。编译器只装进独立构建阶段。这里不需要 Ubuntu Pro、私有软件源或个人令牌。

## 镜像里有哪两条路径

- 简谱调号识别通过 `/opt/scores-ocr/bin/tesseract` 处理预先渲染好的 PNG。英语识别数据由 Debian 的 `tesseract-ocr-eng` 提供，TSV 配置由本次构建提供。
- 五线谱识别由 Audiveris 5.11.0 调用 JavaCPP。只升级命令行工具会漏掉 JAR 内置的另一套原生库。[patch_jni.py](patch_jni.py) 验证四个原始 JAR 的 SHA-256，保留 Java 类和 JNI 绑定，将 x86-64 JAR 中的 `libtesseract.so.5.5` 与 `libleptonica.so.6` 换成本次编译的版本，并移除镜像用不到的两个 ARM64 原生 JAR。文件名中的 5.5.2 是上游绑定版本。核对实际实现时应比较 JAR 中的库和 `/opt/scores-ocr/lib` 中的文件。
- Audiveris 的文字识别还会在内存中读取 TIFF。Leptonica 的 TIFF 实现同时依赖 JPEG，因此两项都保留。Docker 目标为 `linux/amd64`，Apple Silicon 通过容器平台的 x86-64 模拟运行。

## 源码及校验值

[fetch.py](fetch.py) 下载归档并在解压前验证 SHA-256。[build.apt](build.apt) 和 [runtime.apt](runtime.apt) 分列 Debian 13 构建、运行依赖，安装时关闭自动推荐包。构建入口为 `sh deploy/ocr/build.sh`，在 Python 3.12 的独立构建阶段调用。默认并行度为 2，可通过 `OCR_JOBS` 调整。

| 归档 | SHA-256 | 许可 |
| --- | --- | --- |
| [Tesseract 5.5.6](https://codeload.github.com/tesseract-ocr/tesseract/tar.gz/refs/tags/5.5.6) | `0344a7f4dee60cb59aa3898537db71e704657e7ed5d1ab3d4abf21f15c8a6cdd` | Apache-2.0 |
| [Leptonica 1.87.0](https://github.com/DanBloomberg/leptonica/releases/download/1.87.0/leptonica-1.87.0.tar.gz) | `c73363397f96eb1295602bf44d708a994ad42046c791bf03ea0505d829bdb6a7` | BSD-2-Clause |

上游许可随镜像保存在 `/opt/scores-ocr/share/licenses`。版本升级时应重新核对上游标签、摘要、动态库 ABI 和原始 JavaCPP 归档，再运行一次 PNG 调号识别和 PDF 五线谱识别。

## 安全公告覆盖范围

[USN-9221-1](https://ubuntu.com/security/notices/USN-9221-1) 列出的 Tesseract 问题已有上游修复。下表的补丁已纳入 [5.5.6 对应提交](https://github.com/tesseract-ocr/tesseract/commit/fd17c671c51d6f752f5497345b8cd789297042a6)。

| 公告条目 | 上游修复 |
| --- | --- |
| [CVE-2021-36081](https://security-tracker.debian.org/tracker/CVE-2021-36081) | [e6f1562](https://github.com/tesseract-ocr/tesseract/commit/e6f15621c2ab2ecbfabf656942d8ef66f03b2d55)，该公告仅将 Ubuntu 22.04 列为受此项影响 |
| [CVE-2026-119339](https://security-tracker.debian.org/tracker/CVE-2026-119339) | [c053424](https://github.com/tesseract-ocr/tesseract/commit/c053424327352b9d5180aa7540c1f9e67c64f27e)，5.5.4 已修复 |
| [CVE-2026-119340](https://security-tracker.debian.org/tracker/CVE-2026-119340) | [048e923](https://github.com/tesseract-ocr/tesseract/commit/048e92378f1a34dcdaf94bc515c7552ac01f08ef)，5.5.4 已修复 |
| [CVE-2026-119341](https://security-tracker.debian.org/tracker/CVE-2026-119341) | [614e971](https://github.com/tesseract-ocr/tesseract/commit/614e971036d2b95d521057ff63d68d6612429b23)，5.5.4 已修复 |

[USN-9219-1](https://ubuntu.com/security/notices/USN-9219-1) 涉及 Leptonica 的 [CVE-2026-112213](https://security-tracker.debian.org/tracker/CVE-2026-112213)。这里通过关闭 JPEG 2000 解码消除这条处理路径。[上游 jp2kio.c](https://github.com/DanBloomberg/leptonica/blob/1.87.0/src/jp2kio.c#L111) 仅在 `HAVE_LIBJP2K` 生效时编译对应实现。[compile.sh](compile.sh) 设置 `ENABLE_OPENJPEG=OFF`，[build.sh](build.sh) 检查配置宏与动态链接结果。此结论仅适用于这套构建配置，不能推及所有 1.87.0 二进制包。
