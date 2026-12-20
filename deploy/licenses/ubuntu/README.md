# 历史 Ubuntu 系统包的许可与源码

这份索引仅覆盖旧版离线运行包中的 Ubuntu 24.04（Noble）amd64 系统层，供持有该版本的用户查阅。该版 `deploy/runtime/SHA256SUMS` 文件本身的 SHA-256 为 `aa83b6281c1e9d6b22fb99e518309a575823687fc657c9e27ecf33cdcc8e6845`。请勿用历史清单安装旧版依赖或替代当前部署步骤。

## 从系统包找到对应源码

1. 在 [packages.tsv](packages.tsv) 搜索二进制包名，例如 `libc6`。同一行列明安装版本、架构、源码包及其完整版本、`.dsc` 下载地址，以及旧容器内的版权声明路径和文件摘要。版本号中的 epoch 已保留。
2. 在 [source-files.tsv](source-files.tsv) 以源码包名和版本筛选。下载该组所有文件，包含描述文件、原始源码、发行版补丁及构建说明，部分软件包另有签名文件。每行标明文件大小、SHA-256、[Ubuntu 官方归档](https://archive.ubuntu.com/ubuntu/)和[固定日期快照](https://snapshot.ubuntu.com/)地址。
3. 如果需要展开源码，在核对摘要和来源后，可在隔离的 Debian 或 Ubuntu 开发环境中使用 `dpkg-source -x 文件名.dsc`。此操作还需要 `dpkg-dev` 和相应解压工具。

旧容器中的版权文件保留在 `/usr/share/doc/`，通用许可文本在 `/usr/share/common-licenses/`。285 个安装包对应 281 份版权文件。其中 `libgcc-s1`、`libgomp1`、`libstdc++6` 引用 `gcc-14-base` 的声明，`libncursesw6` 引用 `libtinfo6` 的声明。具体许可和附加说明以各包原文为准。

## 自动下载与校验

[fetch.py](fetch.py) 只依赖 Python 3.11 以上的标准库。下面的命令在项目根目录执行。请使用自己的独立目录，输出文件系统需要支持硬链接。脚本校验长度与 SHA-256，连续运行会复用已核验的文件，发现内容冲突会停止。

```bash
tool=deploy/licenses/ubuntu
out="临时他人测试存放/验收/ubuntu-sources"
python3 -B "$tool/fetch.py" --package libc6 --package libc-bin --output "$out"
```

两个二进制包共用 glibc 源码，脚本只下载一份。查看全量清单可以使用 `--all --list`，实际下载全部文件时去掉 `--list`。全量 189 个源码版本、605 个文件共约 1.39 GB，解包需要额外空间。

```bash
python3 -B "$tool/fetch.py" --all --list --output "$out"
```

## 独立复核版本与索引

[indices.tsv](indices.tsv) 记录 2026-12-19 21:00 UTC 快照的 3 个签名发布文件及 12 个包索引，覆盖 noble、noble-security 和 noble-updates 的 main、universe。可用下列命令在安装了 `gpgv` 和可信 `ubuntu-keyring` 的 Ubuntu 机器上重新核对，下载量约 46 MB。

```bash
python3 -B "$tool/fetch.py" --indices --output "$out"
python3 -B "$tool/verify.py" "$out"
```

[verify.py](verify.py) 核实 Ubuntu Archive 2018 签名及每份索引的摘要，用二进制包索引复核源码版本，再对照源码索引验证 605 项记录。它不会安装软件、执行下载的源码或验证当前系统是否适合运行旧版。在其他系统上可加 `--keyring` 指定已独立验证的 Ubuntu 归档公钥环。

官方归档可能替换旧文件，快照也有保留期限。维护者继续分发旧二进制前需核实源码仍可获取，保留适用的源码和构建材料并在必要时补充可用下载地址。此处仅列出 Ubuntu 系统包，未涵盖随其他应用单独提供的库、字库或模型。
