# 更新运行依赖和部署分支

[一键启动](../README.md)由 Compose 在用户电脑上构建同一个 Linux AMD64 镜像。不要把本机的 Python 环境、第三方安装包、模型、测试任务或镜像导出文件提交到 Git。

## 依赖更新

- 在 [Dockerfile](../../Dockerfile) 核实基础镜像标签和摘要。系统包从 Debian 签名仓库取得，[包名](../build/debian.txt)固定，安全更新会改变实际版本。记录本次安装清单可执行 `docker compose exec -T worker dpkg-query -W`。
- 修改 [Python 依赖](../build/requirements.txt) 时，核对 CPython 3.12、Linux AMD64 对应的 wheel，包含间接依赖和每个文件的 SHA-256。构建只接受有摘要的二进制包。
- 逐项比对[上游发行文件](../build/fetch.py)、[应用和模型许可](../licenses/apps/README.md)、[权重](../weights.sha256)和[组件版本](../../Transferring_谱互转/tools/versions.json)。发布时检查上游下载地址可用。若摘要变化，应核实上游发行记录和来源，避免直接接受新摘要。
- [OCR](../ocr/README.md) 变更时要检查命令行和 Audiveris 内置原生库。前者用简谱调号复测，后者用五线谱 PDF 复测。对照源谱核对调号、八度、小节与时值。
- [历史 Ubuntu 索引](../licenses/ubuntu/README.md)仅供旧版溯源。当前镜像使用 Debian。不要再使用旧运行包构建。

## 构建和验收

请使用独立的 Compose 项目名和空闲端口，避免占用工作台已有的数据卷。新建测试环境时，在项目根目录执行以下命令。

```bash
export COMPOSE_PROJECT_NAME=scoresqa SCORES_PORT=19889
docker compose build --no-cache worker
docker compose up -d --no-build --wait
docker compose exec -T worker sha256sum -c deploy/weights.sha256
docker compose exec -T worker tesseract --version
docker compose exec -T web python -B deploy/smoke.py
docker compose down
```

用同一项目名和端口再次启动，检查历史任务和下载。验收脚本会写入合成测试数据。保留用户数据卷，切勿对日常项目执行带 `-v` 的清理命令。

## 发布

在审查并提交 main 后，执行 `python3.12 -B deploy/maintainer/platforms.py HEAD` 检查清单、路径长度、大小写冲突和 Windows 保留名。加 `--create` 更新本地 `codex/windows`、`codex/macos` 和 `codex/linux`。脚本使用独立 Git 索引，仅继承对应平台的父提交。先核对远端是否领先，再检查四个分支的文件、许可、提交身份及测试结果。

发布前请分别核验当前文件与历史对象，留意旧提交、标签、附件、Actions 日志、凭据与第三方再分发条件。不要将含本机数据的开发库历史合并进来。
