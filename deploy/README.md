# SCORES 本机部署

[回到首页](../README.md) · [Compose 配置](../compose.yaml) · [模型校验值](weights.sha256) · [模型与致谢](../README.md#模型与致谢) · [自研代码许可](../LICENSE)

## 开机前

安装 Git 和支持 Linux 容器的 Docker，启动 Docker，确认 `docker info` 可用，`docker compose version` 为 v2.20 或更新版本。请使用仍受维护的 Docker 版本。旧版引擎的回环端口在特定局域网环境下可能被同网段设备访问，详见 [Docker 端口发布说明](https://docs.docker.com/engine/network/port-publishing/)。

**首次构建需要联网。** Docker 会通过 HTTPS 从官方上游获取基础镜像、系统依赖、应用和识谱模型，并在本机编译 OCR。请确保 Docker 的构建环境能访问 Docker Hub、Debian、PyPI、GitHub 和 GNOME 的下载站点。拉取私有仓库需要 GitHub 访问权限，打开工作台无需账号或邀请码。

| 电脑 | 分支 | 进入仓库后启动 | 运行方式 |
| --- | --- | --- | --- |
| Windows | `codex/windows` | 双击 `start-windows.cmd` | Docker Desktop 使用 Linux 容器，可用 WSL2 后端 |
| Mac | `codex/macos` | 双击 `start-macos.command`，或执行 `bash start-macos.command` | Docker Desktop。Apple Silicon 需支持 AMD64 模拟 |
| Linux x86_64 | `codex/linux` | `bash start-linux.sh` | Docker Engine 加 Compose 插件 |

四个分支共用同一份 [Dockerfile](../Dockerfile)，构建 Linux x86-64 镜像。`main` 提供全部启动脚本，平台分支只保留各自需要的入口。Mac 入口会调用通用的 Bash 启动脚本。建议按[首页](../README.md#一键启动)直接克隆目标分支。

可为 Docker 预留 4 个逻辑核、至少 6 GiB 内存。构建缓存、长谱和历史任务都占用磁盘，建议预留 30 GiB 以上。CPU 模式无需显卡驱动或 CUDA。三个平台也可以在项目根目录执行同一组命令。

```bash
docker compose up -d --build --wait
docker compose ps
```

等 `worker` 和 `web` 都显示 `healthy`，在运行 Docker 的电脑上打开 [本机工作台](http://127.0.0.1:18889/)。点「载入示例」，转成 MusicXML。在五线谱或简谱上选中第三小节第一个音，下移八度，看另一张谱上的音是不是跟着走了。

**日常转谱不用联网。** 同一版本的本地镜像还在时，可用 `docker compose up -d --no-build --wait` 直接启动。启动脚本会请求构建，更新代码或清掉构建缓存后，请准备好网络。

## 升级、停止和存储

- 更新时先等任务结束，在对应的平台分支执行 `git pull --ff-only`，再运行启动脚本。保留项目名和数据卷。需要回退时可在同一平台分支检出之前的发布提交，重新构建，并确认原任务仍可读。
- `docker compose down` 停止本项目。下次运行脚本时会重新使用原有任务。**不要使用 `down -v`**，它会移除项目的数据卷。
- 默认项目名为 `scores`，任务保存在 `scores_tasks`，容器内目录为 `/opt/scores/临时他人测试存放/任务`。每次转换保留原件、母谱、可编辑文件、预览和日志。更新或迁移电脑前先备份该卷。不同实例请分别指定 `COMPOSE_PROJECT_NAME` 和 `SCORES_PORT`，以免共用同一份数据或端口。
- Web 只映射到主机的 127.0.0.1。工作台没有用户登录隔离，持有任务链接且能访问服务的人可以获取成品。请勿将本机版直接暴露到公网。
- 每次只执行一个转换任务，最多另等候四个。离线容器使用 2 个逻辑核的 CPU 配额和 4 GiB 内存，Web 容器另有 768 MiB 内存上限。任务卷剩余空间不足 2 GiB 时暂停接单。

### 文件保存在哪里

首次启动由 Compose 自动创建卷。首次提交会在卷内分配独立任务目录。需要在宿主机上拿到成品，直接使用工作台的下载按钮即可。

| 每个任务中的位置 | 内容 |
| --- | --- |
| `输入/source.<后缀>` | 上传的原始字节，文件名由服务统一生成 |
| `运行/master.musicxml` | 用于后续编辑和换格式的母谱 |
| `输出/` | 可编辑谱、成功生成的 PDF、SVG、PNG 和编辑索引 |
| `request.json`、`state.json` | 识别选项、处理状态与可下载的文件清单 |

要确认持久化，上传一份本地谱，保存转换完成后的本机任务链接。等待任务结束后执行 `docker compose down`，再运行同一启动脚本，用原链接重新下载文件。请保留原项目名和端口。

## 常见问题

| 现象 | 操作 |
| --- | --- |
| 18889 被占用 | 在仓库根目录新建或编辑 `.env`，写入 `SCORES_PORT=18890`。再启动，打开脚本输出的地址 |
| 找不到 Docker 或连接失败 | 启动 Docker Desktop，检查 Linux 容器模式。Linux 上检查当前用户的 Docker 权限 |
| Mac 报 `exec format error` | 确认 Docker Desktop 能运行 [linux/amd64 容器](https://docs.docker.com/build/building/multi-platform/)。Apple Silicon 走模拟执行，构建和识谱可能较慢 |
| 启动脚本执行失败 | 在项目目录直接执行上面的 Compose 命令，查看 `docker compose logs --tail=80 worker web` |
| 下载超时或证书错误 | 检查 Docker 的网络、代理和系统时间。恢复后重跑启动脚本，已完成的构建层可复用 |
| 校验失败 | 查看构建日志中的文件名，核对当前分支的校验清单和官方来源。重复失败时请报告文件名、版本和摘要，保留签名和哈希检查 |
| 生成成品但有校对提示 | 对照原页复查节奏、八度线和临时升降号。图片识读仍可能出现错音，尤其要核对转调简谱 |

## 自检

完整自检会用内置练习和合成 MIDI 提交 11 个任务，任务保留在当前实例。也可以用独立项目名和端口另启测试实例。

```bash
docker compose exec -T web python -B deploy/smoke.py
```

自检向当前实例提交任务，检查网页、编辑后原谱保留、可编辑谱往返、双声部 MIDI、五线谱 PDF 和简谱 PNG。它还会核对上传字节、卷内母谱、成品和实际下载结果。对内置四小节练习，五线谱 PDF 和简谱 PNG 回读的调号、音高、八度与起止拍必须逐项吻合。这项检查只覆盖该练习。

Windows 和 Mac 还需检查本机的 Docker Desktop 配置。脚本能启动、Compose 配置能解析，只说明入口可用。请在目标电脑上实际上传一份谱，重启后再试一次下载。

## 镜像里有什么

| 组件 | 构建时如何准备 |
| --- | --- |
| Python 3.12 与 Debian 13 trixie | [Dockerfile](../Dockerfile) 按摘要选取官方 Python 镜像。APT 验证 Debian 仓库签名和软件包摘要，安装[系统依赖](build/debian.txt)。[Python 依赖](build/requirements.txt) 按版本和 SHA-256 安装 |
| 五线谱与简谱 | [下载脚本](build/fetch.py) 校验 MuseScore、Audiveris、Dolce、英语识别数据和 libxml2 的 SHA-256。应用解包和处理阶段断网。再按[模型清单](weights.sha256)核对 Audiveris 主程序、PP-OCR 权重、字典和两份英语数据 |
| 文字识别 | [校验上游源码](ocr/fetch.py)后，[编译](ocr/build.sh) Tesseract 5.5.6 和 Leptonica 1.87.0。[替换脚本](ocr/patch_jni.py)同步更新 Audiveris 的 JavaCPP 归档内的原生库，让它和命令行工具使用同一套 OCR 库 |

工作台与转换进程使用同一份本地镜像，运行时不下载工具或权重。两者均使用 UID 10001、只读根文件系统并放弃全部 Linux capabilities。只有 Web 挂载历史任务卷。转换进程使用 `network_mode: none`，经中转卷上的 Unix 套接字接收任务，完成后清理中转目录。无需特权模式或挂载 Docker 守护进程套接字。

## 许可与维护

[Apache-2.0](../LICENSE) 适用于 SCORES 自研部分。应用、字库、音源、模型和谱源各有自己的授权。准备分发镜像或修改过的工具时，请先查看[第三方许可、署名和对应源码](licenses/apps/README.md)，逐项核对分发要求。另有一份[旧版 Ubuntu 系统包索引](licenses/ubuntu/README.md)，仅供查阅历史版本。

维护者可查看 [OCR 构建与复核](ocr/README.md)和[依赖更新和发布步骤](maintainer/README.md)。
