# 安全与隐私

SCORES 是本机乐谱工作台。默认地址为 `http://127.0.0.1:18889/`。工作台没有账号隔离，能访问服务并持有任务链接的人可以查看原谱和成品。请保留回环地址绑定，不要向公网或局域网转发端口。

## 支持版本与旧副本迁移

当前安全维护基线为工作台 `2026.12.21-2`。`main`、`codex/linux`、`codex/macos` 和 `codex/windows` 使用相同的转换程序和依赖配置。旧版离线运行包已停止分发。新用户可直接按[一键启动](README.md#一键启动)部署。

**历史重建前克隆过项目的用户，请另选空目录，重新克隆原来的分支。** 旧副本与新分支没有共同祖先，无法用 `git pull --ff-only` 跨过这次变更。请勿合并或推回旧历史。如有本地修改，先单独备份，逐项检查后再迁移需要的文件。

1. 等正在转换的任务完成。在旧项目目录记下 Compose 项目名和端口，再执行 `docker compose down`。**不要加 `-v`**，[它会删除项目的数据卷](https://docs.docker.com/reference/cli/docker/compose/down/)。
2. 备份任务卷。默认卷名是 `scores_tasks`，自定义项目通常为 `<项目名>_tasks`。使用 Linux 原生部署时，请单独备份旧目录中的 `临时他人测试存放/`。这些文件不会随 Git 克隆迁移。
3. 在同一个 Docker 环境里沿用原来的 `COMPOSE_PROJECT_NAME` 和 `SCORES_PORT`，从新副本运行对应的启动脚本。用已保存的任务链接核对一份旧谱和下载结果。确认数据可读后再处理旧副本。详见[升级、停止和存储](deploy/README.md#升级停止和存储)。

## 识谱依赖

首次构建需要联网获取依赖，日常转谱在本机完成。Compose 中的转换容器禁用网络，Web 容器负责本机访问。请只处理可信来源的文件，不要向容器挂载凭据、个人目录或 Docker 套接字。

旧版 Ubuntu 运行包中的 Tesseract 和 Leptonica 低于 [USN-9221-1](https://ubuntu.com/security/notices/USN-9221-1) 和 [USN-9219-1](https://ubuntu.com/security/notices/USN-9219-1) 列出的修复版本。只重启旧镜像无法更新这些依赖。

当前 Docker 构建从校验过的源码编译 Tesseract 5.5.6 和 Leptonica 1.87.0，关闭 Leptonica 的 JPEG 2000 解码，并同步替换 Audiveris 在 Java 中加载的两份原生库。详见[源码摘要、修复范围和复核方法](deploy/ocr/README.md)。

启动后可在项目根目录执行以下命令，查看命令行组件版本并核验模型文件。

```bash
docker compose exec -T worker tesseract --version
docker compose exec -T worker sha256sum -c deploy/weights.sha256
```

摘要用于核对文件内容。依赖仍需持续更新，识谱结果也需对照原件校阅。[部署自检](deploy/README.md)会写入示例任务，并核对转调练习的音高、八度和起止拍。

## 私下报告安全问题

原件、母谱、成品和任务日志会保存在本机。请妥善保存数据卷和备份。分享谱例前，检查文件名、作者信息、歌词和内嵌元数据。

发现越权访问、数据泄露或解析文件时的安全问题，请先私下联系维护者。

- 如果仓库的 **Security** 页面提供 **Report a vulnerability**，请通过该入口[私下报告](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately)。
- 如果没有此入口，也没有已知的私密联系方式，可在 Issue 中只询问安全报告渠道。不要公开漏洞细节、真实任务链接、原件、日志或凭据。

请写明版本、操作系统、启动方式、影响范围与脱敏后的复现步骤。仅使用自己的测试环境和自制短谱，移除真实身份信息与本机路径。
