# SCORES HTTP 接口

[工作台说明](README.md) · [服务实现](server.py) · [接口测试](test_api.py)

前后端使用同一来源。默认本地地址为 `http://127.0.0.1:18889`。创建任务使用表单，状态和错误使用 UTF-8 JSON。除下载与预览外，错误体带有 `error` 字符串。任务号是 32 位小写十六进制字符串。不要把实际任务号放进公开示例。

工作台只接受主机名为 `127.0.0.1` 或 `localhost` 的 HTTP 请求，端口可按启动配置更换。任务链接可用于查看原页和下载成品，请勿公开。报告问题前请遮去任务号、文件名、本机路径和谱面内容，避免直接粘贴任务日志。

## 用内置练习验证一次转换

在已启动工作台的电脑上，从项目根目录打开 Bash，确认可以使用 `curl`。下面的命令提交一次示例，并借用 Web 容器里的 Python 读取任务号。若使用 Linux 原生模式，把第二行改成 `reader=(python3 -B)`。如已改端口，请同步调整 `base`。

```bash
base=http://127.0.0.1:18889
reader=(docker compose exec -T web python -B)
curl --noproxy '*' -fsS "$base/health" &&
job=$(curl --noproxy '*' -fsS "$base/api/jobs" -H 'X-Scores-Client: web' \
  -F demo=key-d-g -F format=musicxml -F key=auto |
  "${reader[@]}" -c 'import json,sys; print(json.load(sys.stdin)["id"])') &&
curl --noproxy '*' -fsS "$base/api/jobs/$job"
```

重复执行最后一行可查询进度。看到 `state` 为 `done` 且 `files` 包含 `editable` 后，在同一个终端下载。下面的命令会在本机新建下载目录。需要上传自己的文件时，把提交命令中的 `-F demo=key-d-g` 换成 `-F "source=@文件路径"`。

```bash
folder="$PWD/临时他人测试存放/验收"
mkdir -p "$folder" &&
out=$(mktemp -d "$folder/下载.XXXXXXXX") &&
curl --noproxy '*' -fsS "$base/api/jobs/$job/file/editable" -o "$out/练习.musicxml" &&
printf '已保存至 %s\n' "$out/练习.musicxml"
```

## POST /api/jobs

使用 `multipart/form-data`，请求头为 `X-Scores-Client: web`。这个标记只用于校验调用方式，不提供身份认证。每个字段至多出现一次。以下四个来源必须且只能选一个。

| 字段 | 值 | 作用 |
| --- | --- | --- |
| `source` | 文件 | 上传原件。支持 .xml、.musicxml、.abc、.123、.mid、.midi、.pdf、.png、.jpg、.jpeg、.webp、.tif、.tiff |
| `demo` | `key-d-g` | 使用随项目提供的 D 转 G 练习 |
| `from` | 已完成任务号 | 复用上版母谱换格式或重新排版 |
| `parent` | 已完成且含编辑索引的任务号 | 在上版母谱副本上执行一次编辑，另传 note、operation 和 renderVersion |

| 选项 | 取值与约束 |
| --- | --- |
| `format` | 必填。`musicxml` 五线谱、`jianpu` 简谱 MusicXML、`123` 首调简谱、`abc` ABC 单文件 |
| `key` | 默认 `auto`，可选 `detect` 或 `D`、`Bb`、`F#m` 等调名。完整列表见 [KEY_CHOICES](settings.py)。图像简谱使用原页各段首调标记 |
| `sourceKind` | 图片或 PDF 的谱种。默认 `auto`，可指定 `staff` 或 `numbered` |
| `compareEdition` | 五线谱识谱时传 `on` 启用公开版本对照。指定 `numbered` 时不启用 |
| `voicing` | `auto` 自动判断，`separate` 优先上下声部分写。复用任务时省略会继承原设置 |
| `notation` | 旧格式 ABC 或 .123 原件的同版 JSON 补充文件，仅随 source 上传 |
| `note` | 当前编辑索引的音符编号，形如 `scnote-0`。标号从零开始 |
| `operation` | 从该音符的 `actions` 中选一项，例如 `step-up`、`degree-3`、`octave-down`、`eighth`、`rest`。识读五线谱的乐器八度校正另受声部约束 |
| `renderVersion` | 取上版状态的 `info.renderVersion`。编辑时版本不符返回 409，重新打开谱页选音 |

单份文件上限 8 MiB，图片与 PDF 最多 16 页，单幅位图最多 3,600 万像素。成功入队返回 HTTP 202 和 `{"id":"<任务号>"}`。提交不具备幂等性，已有任务号时应查询原任务。保存修改或换格式都返回新任务号，旧版仍可查询。

## GET /api/jobs/{id}

返回 `id`、`name`、`format`、`parent`、`state`。状态决定下一步。

| 状态 | 客户端处理 |
| --- | --- |
| `queued` | 等待。服务一次运行一个任务 |
| `running` | 可展示 `step`，适当间隔后继续查询 |
| `done` | 检查 `files` 和 `warnings`。用 `info` 读取小节、声部、调号、页数、任务版本以及可选的 MIDI 或识谱信息 |
| `failed` | 显示 `error`，停止轮询。HTTP 查询本身仍可返回 200 |

`parent` 指向上一任务，新任务不会覆盖旧母谱。普通任务最长执行 240 秒，图片与 PDF 最长 960 秒。超时会写入失败状态。前端用 `#job=<任务号>` 恢复已提交的结果。

## 其他 GET 接口

| 路径 | 响应 |
| --- | --- |
| `/health` | 服务名与当前构建版本。该接口不执行真实转谱 |
| `/api/jobs/{id}/file/{kind}` | 按 `files` 白名单返回成品。`editable` 为可编辑成品，`staff` 为 PDF，`numbered` 为简谱 SVG，`page` 为首页 PNG，`editor` 为编辑索引 JSON，`abc-text` 为只读正文 |
| `/api/jobs/{id}/sheet/{page}` | 可点选的编辑器 SVG，页数上限为 `info.editorPages` |
| `/api/jobs/{id}/staff-page/{page}` | 五线谱分页 PNG，按 `info.staffPages` 的长度确定可用页数 |
| `/api/jobs/{id}/original-page/{page}` | 图片或 PDF 的原页 PNG。后续编辑版本沿用原任务的谱页 |

页码从 1 开始。预览文件的下载请求可带 `?download=1`，可编辑成品默认作为附件。响应设置禁止缓存。只有编辑器谱页允许被同源页面嵌入。

## 错误与恢复

| HTTP 状态 | 处理 |
| --- | --- |
| 400 | 核对本机 Host、请求头、来源互斥、格式、调号、编辑动作和补充文件 |
| 404 / 405 | 核对方法、任务号、文件种类、页码与成品可用性 |
| 409 | 重新获取排版版本和编辑索引，再次选音 |
| 413 | 按乐章拆分文件或降低位图尺寸 |
| 429 | 5 个名额已满，稍后重试 |
| 503 | 无法创建任务目录，请检查任务卷的读写权限后重试 |
| 507 | 数据盘剩余空间不足，请检查本机任务卷，至少保留 2 GiB 可用空间 |
