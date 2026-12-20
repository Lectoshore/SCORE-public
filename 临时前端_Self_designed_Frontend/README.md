# 工作台 ｜ 第三小节的 1 跑了！

它跑到 G 调去了。打开首页，点「载入示例」，把四小节转成 MusicXML，先看看第一小节的 D4，再看看第三小节的 G4。顺手把 G4 降一个八度，切回五线谱，应该能找到 G3。若指挥不同意，点「上一版」。

[回项目首页](../README.md) · [提交和下载接口](API.md) · [模型与致谢](../README.md#模型与致谢) · [自研代码许可](../LICENSE)

## 一次转换走哪条路

| 阶段 | 入口 | 负责的事 |
| --- | --- | --- |
| 选谱与交互 | [index.html](index.html)、[studio.js](assets/studio.js)、[edit.js](assets/edit.js) | 上传或载入示例，提交任务，轮询，下载，跨谱面选音及回退 |
| 接收任务 | [server.py](server.py)、[settings.py](settings.py) | 校验来源和字段，分配任务目录，限制并发，准备离线沙箱 |
| 读谱 | [worker.py](worker.py)、[转换入口](../Transferring_谱互转/convert_score.py) | 选择输入分支，生成 MusicXML 母谱，处理调性和编辑请求 |
| 出谱 | [display_score.py](../Transferring_谱互转/display_score.py)、[render_views.py](../Transferring_谱互转/render_views.py) | 分开保存母谱与展示谱，按拍分组、选择谱号和声部，生成 PDF、PNG、SVG |
| 修改与复用 | [score_edit.py](score_edit.py)、[refresh_previews.py](refresh_previews.py) | 从可见音符反查母谱，在新任务上写改动。历史任务可单独重排 |

### 五线谱与简谱

- **五线谱图片与 PDF** 先判断版面和谱行。Audiveris 识读，OpenCV 复核符头、符杠、谱号、附点、连线等证据。矢量页还可利用音乐字形。结果中展开原页，对照有争议的小节。
- **公开出版谱比对** 默认关闭。勾选后，会尝试匹配固定版本的福雷《船歌》和勃拉姆斯《圣摇篮曲》。系统核对整页和连续页序，匹配到的结果附谱源。换了排版或裁切时可能回到直接识读。两份 OpenScore 文件是比对输入，来源与校验值见[谱源清单](../Transferring_谱互转/references/published.json)。
- **简谱图片** 由 Dolce 配合数字、升降号、八度点及小节位置识读。开头缺失调号时可以指定起始调，中途的印刷转调仍需逐段核对。不要把所有数字 1 都当成 C。
- **MIDI** 用 mido、abcmidi 及项目量化规则处理节拍、和弦、独立声部、速度与调号。持续低音和上方旋律挤在同一轨时，可选择「按上下声部分写」。比较演奏时先合并延音，再对照起止拍。
- **可编辑谱** 导出后回读母谱。项目格式的 ABC 和 .123 把记谱补充信息放在文件内部，旧格式可另附同版 notation.json。请下载完整文件，网页中的 ABC 正文只供阅读。

五线谱 PDF 优先由 MuseScore 生成，编辑器使用 Verovio 的可点选 SVG。识读稿排版失败时可尝试从编辑视图生成 PDF，前端会显示告警。首调简谱预览用 Dolce 生成。预览失败时仍可能有已核验的可编辑文件，请按接口返回的成品列表判断。

## 运行条件

**Windows、macOS 和 Linux 都推荐用 [Docker Compose 本机部署](../deploy/README.md)。** 按平台运行仓库根目录的启动脚本。首次构建请保持联网，Docker 会从上游下载工具和模型，在本机准备 Python 3.12、排版和识谱环境。宿主机无需安装 Conda，CPU 就能转谱，硬件选型见[家用电脑配置建议](../README.md#家用电脑能跑吗)。

打开 [本机工作台](http://127.0.0.1:18889/)，不用邀请码。三个平台运行相同的 Linux x86-64 后端，Apple Silicon 需启用 AMD64 模拟。Web 容器通过 Unix 套接字把任务交给[断网的转换进程](compose_worker.py)。运行时无需下载模型。想看看第三小节的 1 有没有跑错，直接跳到[在本机验收](#在本机验收)。

### 权重从哪里来

[Dockerfile](../Dockerfile) 通过 [下载脚本](../deploy/build/fetch.py) 核对官方发布文件的 SHA-256，断网解包后再按[模型清单](../deploy/weights.sha256)核对文件。Audiveris 自带符号分类器，Dolce 提供 PP-OCR 模型和字典。表内相对路径以容器中的 `/opt/scores` 为基准。

| 识谱组件 | 容器内的位置 | 用途 |
| --- | --- | --- |
| Audiveris BasicClassifier | `audiveris.jar` 内的 `res/basic-classifier.zip` | 五线谱音乐符号分类 |
| PP-OCRv4 Det | `.conda/tools/omr/models/ch_PP-OCRv4_det_infer.onnx` | 简谱文字区域检测 |
| PP-OCRv6 Small Rec | `.conda/tools/omr/models/ch_PP-OCRv6_small_rec_infer.onnx` 和同目录的 `ppocrv6_dict.txt` | 简谱文字识别 |
| Tesseract English | `.conda/tools/omr/tessdata/eng.traineddata` | Audiveris 读取五线谱上的文字 |

**简谱还会用到系统英语数据。** [简谱调号定位](../Transferring_谱互转/numbered_keys.py) 在页面没有可用 PDF 文字时调用项目环境里的 `tesseract -l eng`。镜像里的系统英语数据位于 `/usr/share/tesseract-ocr/5/tessdata/`，可用 `docker compose exec -T web tesseract --list-langs` 确认列表中有 `eng`。[五线谱识读入口](../Transferring_谱互转/optical_input.py) 单独指定表中的另一份英语数据。

[命令行和 Audiveris 两条识别路径](../deploy/ocr/README.md)都使用本机编译的 Tesseract 5.5.6 与 Leptonica 1.87.0。构建时会[替换 JavaCPP 归档中的原生库](../deploy/ocr/patch_jni.py)。工作台的自研代码使用 [Apache-2.0](../LICENSE)，第三方应用、模型、字体和谱源保留各自的[许可与署名](../deploy/licenses/apps/README.md)。

### 可选的 Linux 原生开发环境

这条路留给直接调试转换进程的 Linux x86-64 开发者。需要自己备齐系统库、识谱环境、模型和排版工具。只想用工作台的话，上面的 Compose 会把这些事做好。

- **检出位置**　选用支持符号链接、执行权限且区分大小写的文件系统。建议使用较短的路径，较长的嵌套路径下曾遇到 MuseScore 初始化崩溃。请避开 `/tmp`，工作进程会将其替换为任务自己的临时目录。
- **系统依赖**　宿主机需支持 Linux 用户命名空间和 [bubblewrap 沙箱](server.py)。准备 `bubblewrap`，参考[镜像依赖清单](../deploy/build/debian.txt)备齐 abcmidi、Poppler、Xvfb、xauth、字体、图形库与英语识别数据。使用 [start.sh](start.sh) 还需要 systemd 和 `ss`。

在项目根目录执行以下命令，使用本机 Conda 创建 Python 环境。已有该环境时请跳过。

```bash
CONDA_PKGS_DIRS="$PWD/.conda/pkgs" CONDA_REGISTER_ENVS=false \
  PIP_NO_CACHE_DIR=1 conda env create --prefix "$PWD/.conda/envs/SCORES" \
  --file environment.yml --no-default-packages
```

[environment.yml](../environment.yml) 提供 Python 3.12 和转换依赖。接下来按 [Dockerfile](../Dockerfile)、[OCR 构建脚本](../deploy/ocr/build.sh)和[工具版本清单](../Transferring_谱互转/tools/versions.json)自行准备下表中的文件。路径以仓库根目录为准。保留可执行权限和相对软链接。原生沙箱只挂载指定目录，登录终端里能找到某个命令，转换进程却可能看不到。

| 组件 | 原生工作进程需要的文件 |
| --- | --- |
| Tesseract 5.5.6 与 Leptonica 1.87.0 | `.conda/envs/SCORES/bin/tesseract`，以及同一环境 `.conda/envs/SCORES/lib/` 下的 `libtesseract.so.5.5` 和 `libleptonica.so.6` |
| 简谱的英语数据和 TSV 配置 | 系统目录 `/usr/share/tesseract-ocr/5/tessdata/` 下的 `eng.traineddata` 和 `configs/tsv` |
| Audiveris 5.11.0 与识谱模型 | 在 `.conda/tools/omr/` 准备 Audiveris。对刚解包的 Audiveris 副本运行 [patch_jni.py](../deploy/ocr/patch_jni.py)，两个参数依次为 `.conda/tools/omr/audiveris-5.11.0/opt/audiveris/lib/app` 和 `.conda/envs/SCORES`。仅更新命令行工具不会改变 JavaCPP 加载的库 |
| MuseScore 4.6.5 | `.conda/tools/musescore-4.6.5/` 下的 `squashfs-root/` 及 `x11/usr/bin/xvfb-run` |
| Dolce 0.9.0 | 请自行准备 `.conda/tools/dolce-runtime/` 中的动态加载器和运行库 |
| MIDI 基线 | 按 Dockerfile 的 `ln -s` 命令建立 `Transferring_谱互转/tools/midi-baseline` 到基线脚本目录的相对软链接 |

先用 `.conda/envs/SCORES/bin/tesseract --version` 核实两项版本，再用 `.conda/envs/SCORES/bin/tesseract --list-langs` 确认含有 `eng`。[prepare.sh](prepare.sh) 会准备任务目录、示例和公开谱索引。[准备脚本](prepare_omr.sh) 会核验原生 OCR 环境。[原生助手](prepare_native.py) 首次按需下载并校验 Dolce 程序、字体、PDFium、PP-OCR 模型、字典和 Audiveris 独立英语数据。重新解包 Audiveris 后需要重新替换原生库。

## 在本机验收

**Compose 部署** 在项目根目录运行 `docker compose exec -T web python -B deploy/smoke.py`。自检会在当前实例创建并保留测试任务。若只想提交一次练习，可使用[接口示例](API.md#用内置练习验证一次转换)。

**Linux 原生开发** 备齐上述依赖后，在项目根目录运行下列命令。

```bash
bash 临时前端_Self_designed_Frontend/prepare.sh
python_bin="$PWD/.conda/envs/SCORES/bin/python"
"$python_bin" -B 临时前端_Self_designed_Frontend/test_api.py -v
"$python_bin" -B 临时前端_Self_designed_Frontend/verify_pipeline.py
"$python_bin" -B 临时前端_Self_designed_Frontend/server.py --host 127.0.0.1 --port 18889
```

前两项验证使用独立临时目录。接口测试检查拒绝路径与历史版本。转换验证会调用真实排版和识谱进程，用转调练习生成 PDF 和简谱图片，用合成 MIDI 检查上下声部，单独报告识读偏差。

原生模式的浏览器验收请在另一个终端对**同一项目副本**运行。它会创建任务和验收截图，需另行准备 Playwright、可用的 Node 驱动和 Chromium。必要时设置 `PLAYWRIGHT_NODEJS_PATH` 指向兼容的 Node。把 `CHROME` 设置为可执行的浏览器路径。

```bash
.conda/envs/SCORES/bin/python -B 临时前端_Self_designed_Frontend/verify_web.py \
  http://127.0.0.1:18889 --chrome "$CHROME"
```

## 部署和回退

前端仅随项目供本机部署。原生 server.py 和 [start.sh](start.sh) 只监听 127.0.0.1。Compose 在容器内部接收网桥请求，宿主机仅映射回环端口。工作台没有用户登录隔离，请勿设置公网转发。

Linux 上的 start.sh 会创建临时 systemd 服务，使用 CPU 配额 200%、内存上限 4 GiB。一次运行一个转换任务，最多另有四个等待名额。

```bash
bash 临时前端_Self_designed_Frontend/start.sh 18889
systemctl status scores-test-workbench.service
curl --noproxy '*' -fsS http://127.0.0.1:18889/health
```

已运行时启动脚本会报告当前服务并退出。发布前保留旧版本和本机运行目录，等 queued 和 running 清零。确认目标单元后执行 `systemctl stop scores-test-workbench.service`，用新版本启动并核对健康检查和已有结果。回退时恢复旧程序、相应运行依赖与原启动命令，保持原任务路径。旧版可能依赖本机的历史示例，请先核实。勿对有用户原件的目录执行清理式检出。

历史重排通过 `refresh_previews.py` 处理。传入任务号可限定范围，**不传任务号会遍历所有任务**。只有新结果通过检查后才切换排版目录，失败时保留原版。该命令会写入任务数据，日常启动和接口验证不需要它。
