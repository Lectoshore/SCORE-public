# SCORES ｜ 32 分休止，哈哈！

![SCORES 五线谱与简谱互转。C 大调四四拍，E4、G4、A4、G4、E4 对应简谱 3、5、6、5、3，第二拍的 5 和 6 是两个八分音符。](docs/score.svg)

**给乐谱换个写法。** 把 PDF、图片、MIDI 或可编辑谱交进来，在五线谱、首调简谱、ABC 和 .123 之间转换。想把第三小节的第一个音降个八度？点中它，改完保存，还能退回上一版。

[一键启动](#一键启动) · [试试转调](#转调) · [电脑配置](#家用电脑能跑吗) · [参与维护](CONTRIBUTING.md) · [安全与隐私](SECURITY.md)

> 请只上传来源可信的文件，查看[识谱依赖的安全提示](SECURITY.md#识谱依赖)。识谱和编辑还在持续改进。排练前记得对照原件检查，复杂段落可导出到惯用的打谱软件继续编辑。

> **自研代码采用 [Apache-2.0](LICENSE)，允许商用。** 第三方软件、模型和谱源保留各自的许可。详见[模型与致谢](#模型与致谢)和[使用与分发](#使用与分发)。

## 欢迎一起给谱面挑刺

目前转谱算法和编辑台还存在很大问题,我正在努力更新优化中.

我最近在做现代记谱法的转谱优化。

如果你读谱时在某个小节卡了壳，欢迎[提个 Issue](https://github.com/Lectoshore/SCORE-public/issues/new)。贴一两小节你有权分享的谱例，写清从什么格式转到什么格式、现在排成什么样、你会怎么记。能附一张手写改谱图就更好了。也欢迎直接联系我的邮箱，一起改排版、补测试、维护这个库。

> **Windows 部署分支**　先启动 Docker，在资源管理器中双击 `start-windows.cmd`。也可以用 `docker compose up -d --build --wait`。

## 一键启动

先安装 Git，打开支持 Linux 容器的 Docker 和 Compose v2.20 或更高版本。Windows 和 macOS 可以使用 Docker Desktop。选自己的系统，只运行对应的一组命令。已有对应平台副本时，在仓库内运行 `git pull --ff-only`，再运行同一个启动脚本即可。

### Windows

在 PowerShell 或命令提示符执行。也可以双击目录中的 `start-windows.cmd`。

```powershell
git clone --depth 1 --single-branch -b codex/windows https://github.com/Lectoshore/SCORE-public.git SCORE-public
cd SCORE-public
.\start-windows.cmd
```

### macOS

在终端执行，或在检出后双击 `start-macos.command`。Apple Silicon 需要 Docker Desktop 能运行 [Linux AMD64 容器](https://docs.docker.com/build/building/multi-platform/)，首次构建和识谱可能较慢。

```bash
git clone --depth 1 --single-branch -b codex/macos https://github.com/Lectoshore/SCORE-public.git SCORE-public
cd SCORE-public
bash start-macos.command
```

### Linux

适用于 x86_64 和 Docker Engine，当前机器需要能访问 Docker。

```bash
git clone --depth 1 --single-branch -b codex/linux https://github.com/Lectoshore/SCORE-public.git SCORE-public
cd SCORE-public
bash start-linux.sh
```

三个分支均可在仓库根目录用同一条命令启动。

```bash
docker compose up -d --build --wait
```

出现就绪提示后，在部署这套程序的电脑上打开 `http://127.0.0.1:18889/`。端口冲突时，在项目根目录的 `.env` 文件中单独写一行 `SCORES_PORT=18890`，再运行启动脚本。用 `docker compose down` 停止，保留保存任务的卷。不要加 `-v`，它会删除卷中的原件和成品。

**首次构建需要联网。** Docker 自动从 Docker Hub、Debian、PyPI、GitHub 和 GNOME 获取运行库、排版工具与模型，核验下载内容并在本机编译 OCR。请留出下载和编译时间。无需手工装 Python、Java、MuseScore、Tesseract 或 CUDA。镜像建好后，转谱在本机完成。断网重启可执行 `docker compose up -d --no-build --wait`。所有平台共用 Linux AMD64 后端。Linux x86_64 已跑通容器部署、上传和重启后读取。Docker Desktop 整机部署尚未实测。详见[容器说明与故障排查](deploy/README.md)。

## 转调

随仓库提供的示例只有 [D-G.123](示例/D-G.123)。在工作台点击「载入示例」并开始转换。第一小节第一个音是 D4，第三小节转到 `1=G`，第一个音变为 G4。在简谱编辑里把后者降一个八度，五线谱对应位置应变为 G3，前两小节保持原样。

| 手上有什么 | 交给谁处理 | 需要留意什么 |
| --- | --- | --- |
| MusicXML、项目导出的 ABC 或 .123 | 互转程序回读并核对母谱 | 请保留文件中的记谱补充信息。旧版分文件谱需附同版 notation.json |
| MIDI | 按拍点转录，分析调号、和弦和复声部 | MIDI 省略了很多书面记谱信息，同轨上下声部可选「按上下声部分写」 |
| 印刷 PDF、PNG、JPEG、WebP、TIFF | 五线谱走 Audiveris 与图像复核，简谱走 Dolce 与文字定位 | 对照原页检查节奏、临时升降号、八度点、连线和转调 |
| 想继续改的谱 | 在五线谱或简谱上点选音符 | ABC 正文只读。编辑和换格式都会产生新版本 |

**回读时核对什么？** 后台以 MusicXML 4.0 保留声部、音高和时值。展示层按节拍整理连杠、休止和延音，必要时调整谱号。导出回读验证的是转换过程，原件识读仍可能出错。尤其是把转调简谱先印成图片再读回来时，请核对第 2、4 小节的时值和整段音高。

## 家用电脑能跑吗？

**识谱、转谱和排版都用 CPU，无需独立显卡或 CUDA。** 有 RTX 4080 等游戏卡也可以用，当前版本不会调用它加速。下表按一人使用、一次转换一份谱估算，未在每一档家用硬件上实测。

| 配置 | 偶尔转几页 | 经常处理多页 PDF |
| --- | --- | --- |
| CPU | 4 核 | 6～8 核 |
| 系统内存 | 8 GB | 16 GB |
| SSD 可用空间 | 10 GB | 30 GB 以上，长期保留原件和成品请另留空间 |
| 显卡 | 核显即可 | 核显即可 |

我们把服务限制到 2 个逻辑核的 CPU 时间、4 GiB 内存，在 Xeon Gold 6348 上测了 11 份输入。成功出谱的样本中，16 页连续五线谱占用最高，整个任务峰值约 **932 MiB**，耗时约 **110 秒**。另有一份拼接谱占用约 1.18 GiB，因无法识读成完整乐章而失败。谱面密度和页数都会影响用时，这些数字只代表本次测试。

## 开发者直接在 Linux 运行

本节仅供已经备好 Linux 原生工具链的开发者参考，目标平台为 Linux x86_64。四个分支均不包含宿主机的 `.conda` 目录。首次运行推荐使用 [Docker Compose](#一键启动)，容器会自动准备依赖。

1. 将仓库检出到区分大小写、保留符号链接和执行权限的 Linux 文件系统。建议用较短的路径，如 `~/SCORE`，避开 `/tmp`。
2. 先核对[系统依赖和识谱权重](临时前端_Self_designed_Frontend/README.md#运行条件)。[environment.yml](environment.yml) 给出 Python 依赖，宿主机还需单独准备 MuseScore、MIDI 转换脚本链接、[新版 OCR 和相应英语数据](deploy/ocr/README.md)等原生工具。
3. 在项目根目录执行初始化，准备运行目录、出版谱索引和四小节示例。

```bash
bash 临时前端_Self_designed_Frontend/prepare.sh
```

### 先在本机试，不必开端口

想先检查转换效果，可以运行下面的命令，生成五线谱、简谱和 ABC 三份文件。只想使用网页可以跳到下一节。

```bash
export PATH="$PWD/.conda/envs/SCORES/bin:$PATH"
export SCORES_DOLCE_RUNTIME="$PWD/.conda/tools/dolce-runtime"
out=$(mktemp -d "$PWD/临时他人测试存放/验收/试奏.XXXXXXXX")
engine=Transferring_谱互转
python -B "$engine/convert_score.py" 示例/D-G.123 "$out/五线谱.musicxml"
python -B "$engine/convert_score.py" "$out/五线谱.musicxml" "$out/简谱.musicxml" --numbered
python -B "$engine/convert_score.py" "$out/五线谱.musicxml" "$out/乐谱.abc"
printf '输出目录 %s\n' "$out"
```

### 启动本机工作台

准备完成后运行下面的命令，在同一台电脑上打开 `http://127.0.0.1:18889/`。如果自定义了监听端口，请把地址中的 18889 换成实际端口。退出时按 Ctrl+C。请使用空闲端口和独立的数据目录，避免与现有服务共用任务队列。

```bash
.conda/envs/SCORES/bin/python -B 临时前端_Self_designed_Frontend/server.py --host 127.0.0.1 --port 18889
```

## 哪段代码在忙什么

- [工作台说明](临时前端_Self_designed_Frontend/README.md) 包含运行条件、前后端分工、识谱细节、验证、启动和回退。
- [接口文档](临时前端_Self_designed_Frontend/API.md) 从提交四小节示例开始，介绍轮询、下载、修改与版本冲突。
- [转换入口](Transferring_谱互转/convert_score.py) 和[识谱入口](Transferring_谱互转/optical_input.py) 负责格式互转和图片、PDF 识读。
- [第三方中英注释对照](Transferring_谱互转/双语注释_BilingualNotes/README.md) 可按行号查阅 ABC 工具、Dolce 用法与 MusicXML 规范。
- [ABC 与 MIDI 基线](ABC与MIDI互转基线_abc-midi-baseline/使用说明_README.md) 用于单独检查 MIDI 和 ABC 之间的往返。

## 模型与致谢

感谢下面这些项目的作者、模型维护者和乐谱转录者。

| 你在用什么 | 谁在处理 | 上游来源和许可 |
| --- | --- | --- |
| 五线谱图片和 PDF | [Audiveris 5.11.0](https://github.com/Audiveris/audiveris/tree/5.11.0) 内置的 [BasicClassifier](https://github.com/Audiveris/audiveris/blob/5.11.0/app/res/basic-classifier.zip) 识别记谱符号，SCORES 用 [OpenCV](https://opencv.org/) 复核图像 | Audiveris 项目采用 [AGPL-3.0](https://github.com/Audiveris/audiveris/blob/5.11.0/LICENSE) |
| 简谱图片、.123 转换与简谱排版 | 感谢 lodebar2026 的 [Dolce 0.9.0](https://github.com/lodebar2026/dolce/releases/tag/v0.9.0)，提供简谱识读、转换和排版工具 | [Dolce 代码为 MIT，Bravura 字体另适用 SIL OFL 1.1](https://github.com/lodebar2026/dolce/blob/v0.9.0/LICENSE) |
| 简谱中的数字和歌词 | [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) 的 PP-OCRv4 检测模型定位文字，PP-OCRv6 Small 识别模型配合[字典](https://github.com/PaddlePaddle/PaddleOCR/blob/b03f46425e8ff4442b268ce449e3eef758146cd4/ppocr/utils/dict/ppocrv6_dict.txt) 读出内容 | 两份 ONNX 和字典取自 [Dolce 的 OCR 目录](https://github.com/lodebar2026/dolce/tree/v0.9.0/public/redist/ocr)，[上游致谢](https://github.com/lodebar2026/dolce/blob/v0.9.0/README.md#致谢)标注 [Apache-2.0](https://github.com/PaddlePaddle/PaddleOCR/blob/b03f46425e8ff4442b268ce449e3eef758146cd4/LICENSE) |
| 五线谱文字、简谱中的 `1=D` 和 `1=G` | [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) 的两套英语数据分别供 Audiveris 和简谱调号定位使用 | [tessdata 4.1.0](https://github.com/tesseract-ocr/tessdata/blob/4.1.0/LICENSE) 与 [tessdata_fast 4.1.0](https://github.com/tesseract-ocr/tessdata_fast/blob/4.1.0/LICENSE) 均为 Apache-2.0 |

**核对本机模型**　首次构建自动取回模型，校验失败会中止。可查看[权重和字典校验值](deploy/weights.sha256)、[应用下载清单](deploy/build/fetch.py)和[工具版本](Transferring_谱互转/tools/versions.json)。Compose 启动后可在项目根目录执行以下命令，第一条校验文件，第二条实际提交 11 个示例任务并下载成品。

```bash
docker compose exec -T worker sha256sum -c deploy/weights.sha256
docker compose exec -T web python -B deploy/smoke.py
```

### 排版、互转和参考谱

- [MuseScore Studio 4.6.5](https://github.com/musescore/MuseScore/blob/v4.6.5/LICENSE.txt)（GPL-3.0）负责五线谱 PDF 与乐器定义，[Verovio](https://pypi.org/project/verovio/6.4.1/)（LGPL-3.0）生成编辑器中的可点选 SVG。简谱 SVG 使用 [FontTools](https://github.com/fonttools/fonttools) 把变音记号绘制为路径，查看时无需安装乐谱字体。感谢 [Bravura](https://github.com/steinbergmedia/bravura) 和 [Leland](https://github.com/MuseScoreFonts/Leland) 的字体作者。
- 感谢 Willem G. Vree 等维护的 [abc2xml 和 xml2abc](Transferring_谱互转/tools/abc)（LGPL）、Paul T. McGuire 的 pyparsing（MIT）、[Mido](https://github.com/mido/mido)、[abcMIDI](https://github.com/sshlien/abcmidi) 和 [W3C MusicXML 4.0](https://www.w3.org/2021/06/musicxml40/)。
- 勾选「对照已收录的公开五线谱版本」后可用到 [OpenScore Lieder Corpus](https://github.com/OpenScore/Lieder/tree/38c5db510224d9facdc4b08d741fc788cfb58ea8) 的两份 [CC0 转录谱](https://github.com/OpenScore/Lieder/blob/38c5db510224d9facdc4b08d741fc788cfb58ea8/LICENSE.txt)。感谢 markpearse 转录福雷[《船歌》](https://musescore.com/openscore-lieder-corpus/scores/6772888)，Vinckenbosch 转录勃拉姆斯[《圣摇篮曲》](https://musescore.com/openscore-lieder-corpus/scores/6320420)。[谱源清单](Transferring_谱互转/references/published.json)记录了原页和校验值。

## 使用与分发

**SCORES 自研部分采用 [Apache License 2.0](LICENSE)。** 许可范围包括项目有权授权的自研代码、脚本、配置和文档。你可以使用、修改和分发这些内容，也可以把它们集成到闭源商业产品中，或用于收费转谱服务。

再分发时，请随附许可证副本，在改过的文件中显著标明修改，并按[第 4 条](LICENSE#L90-L129)保留适用的版权、专利、商标、署名和 NOTICE 声明。贡献者授予的专利许可范围及终止条件见[第 3 条](LICENSE#L74-L88)。

第三方组件按各自条款使用。可查阅[软件、字体和模型的许可与来源](deploy/licenses/apps/README.md)、[OCR 版本与构建说明](deploy/ocr/README.md)和[历史 Ubuntu 系统包索引](deploy/licenses/ubuntu/README.md)。公开分发代码、运行包或镜像前，请逐项核实模型转换记录、字体、音色、PDFium 和系统包的许可，保留版权、许可文本和适用的 NOTICE。对 GPL、LGPL 和 AGPL 组件还需按分发方式核对对应源码的提供义务。通过网络提供修改过的 AGPL 程序时，请核对其第 13 条。致谢不能替代这些工作。

自研许可不会自动套用到你上传或导出的乐谱。发布、演出或出售谱面前，请另行确认作品、编曲和谱面版本的相关权利。

## 原谱留在你的机器上

工作台仅在本机部署。Compose 首次启动会自动创建本机 Docker 数据卷 `scores_tasks`，每份谱单独保存原件、母谱和成品，无需手动建目录。工作台默认仅监听 127.0.0.1。原生工作台把上传、任务、成品、日志与验收输出写在 `临时他人测试存放/`。该目录由准备脚本创建，整体受 Git 忽略。目录名中的「临时」不代表文件会自动过期。**持有任务链接的人可以查阅结果**，请勿把任务号、原谱或浏览器截图贴进公开问题单。
