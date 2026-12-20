"""工作台 HTTP 入口。接收文件、调度任务、按白名单返回成品，谱面解析交给离线进程。"""

import argparse
import errno
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import BoundedSemaphore

from flask import Flask, abort, jsonify, request, send_file
from settings import (
    BUILD,
    CONVERSION_TIMEOUT,
    DEMOS,
    EXAMPLES,
    EXPERIMENT,
    FORMATS,
    FRONT,
    INSTRUMENT_OCTAVES,
    JOBS,
    KEY_CHOICES,
    MAX_FILE,
    MAX_JOBS,
    MIN_FREE_BYTES,
    OPTICAL_TIMEOUT,
    PREVIEWS,
    PREVIOUS_EDITIONS,
    PROJECT,
    RUNTIME,
)
from waitress import serve
from werkzeug.datastructures import FileStorage
from werkzeug.exceptions import HTTPException

sys.path.insert(0, str(EXPERIMENT))
from optical_input import SUFFIXES as OPTICAL_SUFFIXES  # noqa: E402

app = Flask(__name__, static_folder=None)
app.config.update(
    # 容器可在内部监听所有接口，但浏览器、健康检查和自检都只用本机地址。
    TRUSTED_HOSTS=["127.0.0.1", "localhost"],
    MAX_CONTENT_LENGTH=2 * MAX_FILE + 65536,
    MAX_FORM_PARTS=9,
    MAX_FORM_MEMORY_SIZE=256 * 1024,
)
UPLOAD_SUFFIXES = {
    ".mid",
    ".midi",
    ".abc",
    ".123",
    ".xml",
    ".musicxml",
    *OPTICAL_SUFFIXES,
}
# 同时只跑一个排版或识谱进程。名额包括正在执行的任务和等待中的任务。
pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="scores")
slots = BoundedSemaphore(MAX_JOBS)
ASSETS = {"site.css", "studio.js", "edit.js", "mark.svg"}


def write_json(path, value):
    # 轮询可以和任务推进并发执行。同目录原子替换，避免读到半段 JSON。
    temp = path.with_suffix(".new")
    temp.write_text(json.dumps(value, ensure_ascii=False))
    temp.replace(path)


def read_json(path):
    return json.loads(path.read_text())


def sandbox(job):
    conda = PROJECT / ".conda"
    portable = conda / "tools/musescore-4.6.5"
    dolce = conda / "tools/dolce-runtime"
    cmd = [
        "bwrap",
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        "--cap-drop",
        "ALL",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/bin",
        "/bin",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib64",
        "/lib64",
        "--dev",
        "/dev",
        "--proc",
        "/proc",
    ]
    # 不挂载项目根目录。转换程序、字体和依赖只读，任务仅能写入自己的目录。
    readonly = [
        Path("/etc/ld.so.cache"),
        Path("/etc/fonts"),
        Path("/etc/X11"),
        Path("/etc/alternatives"),
        Path("/etc/passwd"),
        Path("/etc/localtime"),
        conda / "envs/SCORES",
        dolce,
        portable / "squashfs-root",
        portable / "x11",
        EXPERIMENT / "tools",
        *(
            (EXPERIMENT / "tools/midi-baseline" / f).resolve()
            for f in ("toolabc_driver_20261021.py", "toolabc_canonicalize_20261021.py")
        ),
        *sorted(EXPERIMENT.glob("*.py")),
        FRONT / "worker.py",
        FRONT / "settings.py",
        FRONT / "score_edit.py",
    ]
    submission = read_json(job / "request.json")
    if submission["suffix"] in OPTICAL_SUFFIXES:
        readonly.append(conda / "tools/omr")
        if submission.get("compareEdition") and (EXAMPLES / "公开出版谱").is_dir():
            readonly.append(EXAMPLES / "公开出版谱")
    for path in readonly:
        cmd.extend(["--ro-bind", str(path), str(path)])
    cmd.extend(
        [
            "--bind",
            str(job),
            "/job",
            "--bind",
            str(job / "运行/tmp"),
            "/tmp",
            "--bind",
            str(job / "运行/shm"),
            "/dev/shm",
            "--chdir",
            "/job/运行",
            str(conda / "envs/SCORES/bin/python"),
            "-B",
            str(FRONT / "worker.py"),
        ]
    )
    env = {
        "PATH": str(conda / "envs/SCORES/bin") + ":/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "TZ": "Asia/Shanghai",
        "PYTHONNOUSERSITE": "1",
        "TMPDIR": "/tmp",
        "XDG_CACHE_HOME": "/job/运行/cache",
        "XDG_CONFIG_HOME": "/job/运行/config",
        "XDG_DATA_HOME": "/job/运行/data",
        "SCORES_DOLCE_RUNTIME": str(dolce),
        "QT_QUICK_BACKEND": "software",
        "QT_OPENGL": "software",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
    }
    return cmd, env


def process(job):
    status = job / "state.json"
    try:
        write_json(status, {"state": "running"})
        limit = (
            OPTICAL_TIMEOUT
            if read_json(job / "request.json")["suffix"] in OPTICAL_SUFFIXES
            else CONVERSION_TIMEOUT
        )
        endpoint = os.environ.get("SCORES_WORKER_SOCKET")
        if endpoint:
            # 容器间只转交当前任务。离线进程异常时不能回退到联网的 Web 容器执行。
            from compose_worker import dispatch

            result = dispatch(job, Path(endpoint), limit)
        else:
            cmd, env = sandbox(job)
            with (job / "运行/worker.log").open("ab") as log:
                subprocess.run(
                    cmd, stdout=log, stderr=log, env=env, check=True, timeout=limit
                )
            result = read_json(job / "运行/result.json")
    except subprocess.TimeoutExpired:
        result = {"state": "failed", "error": "任务超过处理时限，请按乐章拆分后重试。"}
    except Exception as exc:
        # 子进程参数及文件异常可能包含用户路径和任务号，服务日志只保留异常类别。
        app.logger.error("转换工作进程异常（%s）", type(exc).__name__)
        result = {"state": "failed", "error": "转换服务中断，请重新提交这份谱。"}
    try:
        write_json(status, result)
    finally:
        slots.release()


def recover():
    # 正常完成和已失败的任务保留原状，避免重启时重复派生谱面。
    for state in JOBS.glob("*/state.json"):
        try:
            saved = read_json(state)
            # 单个状态文件即使能解码，也可能不符合任务结构。不能让它阻止服务启动。
            if not isinstance(saved, dict) or not isinstance(saved.get("state"), str):
                raise ValueError("任务状态格式异常")
        except (OSError, ValueError) as exc:
            app.logger.error(
                "无法读取单个任务的状态（%s），保留原件并继续恢复其他任务",
                type(exc).__name__,
            )
            continue
        if saved.get("state") in {"queued", "running"}:
            if slots.acquire(blocking=False):
                pool.submit(process, state.parent)
            else:
                write_json(
                    state,
                    {
                        "state": "failed",
                        "error": "服务重启，任务未能恢复，请重新提交。",
                    },
                )


@app.after_request
def headers(response):
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
            "connect-src 'self'; frame-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
        }
    )
    # 仅放行同源谱页嵌入编辑器，其余下载文件在受限上下文中打开。
    if request.endpoint == "output" and response.mimetype not in {
        "application/pdf",
        "image/png",
    }:
        response.headers["Content-Security-Policy"] = (
            "sandbox; default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"
        )
    if request.endpoint == "sheet":
        response.headers["Content-Security-Policy"] = (
            "sandbox allow-same-origin; default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'"
        )
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
    return response


@app.errorhandler(HTTPException)
def http_error(exc):
    labels = {
        409: "谱面已重新排版，请刷新页面后点选音符。",
        404: "未找到文件或任务。",
        413: "单份文件最多 8 MiB。",
        405: "请求方式不正确。",
    }
    return jsonify(error=labels.get(exc.code, "请求无法处理。")), exc.code


@app.get("/")
def index():
    return send_file(FRONT / "index.html")


@app.get("/assets/<name>")
def asset(name):
    if name not in ASSETS:
        abort(404)
    return send_file(FRONT / "assets" / name)


@app.get("/health")
def health():
    return jsonify(service="SCORES", version=BUILD)


def send_product(path, **options):
    """旧任务可能只剩索引。缺失成品时返回与不存在的资源相同的 JSON 错误。"""
    if not path.is_file():
        abort(404)
    return send_file(path, **options)


def save_upload(upload, destination):
    with destination.open("xb") as output:
        total = 0
        while block := upload.stream.read(131072):
            total += len(block)
            if total > MAX_FILE:
                abort(413)
            output.write(block)
    if not total:
        raise ValueError("文件为空，请重新选择。")


@dataclass(frozen=True)
class Submission:
    """校验通过的任务。原件来自上传流或服务端解析过的只读路径。"""

    metadata: dict
    original: FileStorage | Path
    companion: FileStorage | None


def requested_edit(previous, state, form):
    """用当前排版的索引反查母谱，忽略浏览器提供的任何母谱位置。"""
    if "editor" not in state.get("files", []):
        raise ValueError("上一个版本尚未准备好编辑。")
    info = state["info"]
    # 排版切换或回退时，同一个编号可能已指向另一条延音链。旧版无版本号时兼容空值。
    if form.get("renderVersion", "") != (info.get("renderVersion") or ""):
        abort(409)

    node, operation = form.get("note", ""), form.get("operation", "")
    mapping = read_json(previous / "运行/editor-map.json")
    if node not in mapping or not re.fullmatch(r"scnote-[0-9]+", node):
        raise ValueError("找不到选中的音符。")
    editor = read_json(previous / "输出/editor/index.json")
    note = editor["notes"][int(node.removeprefix("scnote-"))]
    allowed = list(note["actions"])
    if operation in INSTRUMENT_OCTAVES:
        # 对识读的五线谱，乐器八度校正作用于整个声部，不能放宽为任意移调。
        part = editor["parts"][note["p"]]
        if (
            info.get("optical", {}).get("kind") == "staff"
            and mapping[node]
            and "sharp" in allowed
            and part.get("instrumentOctave", 0) is not None
        ):
            allowed.append(operation)
    if operation not in allowed:
        raise ValueError("此处的声部、连音或小节时值不支持这项修改。")
    return {
        "note": node,
        "operation": operation,
        "refs": mapping[node],
        "allowed": allowed,
    }


def parse_submission(form, files):
    """四种输入互斥。完成字段、历史版本和来源校验后才能创建任务目录。"""
    target, key = form.get("format"), form.get("key", "auto")
    kind, voicing = form.get("sourceKind", "auto"), form.get("voicing")
    if target not in FORMATS:
        raise ValueError("请选择导出格式。")
    if key not in KEY_CHOICES:
        raise ValueError("请选择有效调性。")
    if kind not in {"auto", "staff", "numbered"}:
        raise ValueError("请选择有效的原件谱种。")
    if voicing not in {None, "auto", "separate"}:
        raise ValueError("请选择有效的五线谱声部设置。")

    demo, parent, reuse = form.get("demo"), form.get("parent"), form.get("from")
    upload, companion = files.get("source"), files.get("notation")
    if any(len(fields.getlist(k)) > 1 for fields in (form, files) for k in fields):
        raise ValueError("每个字段只能提交一次。")
    if sum(bool(value) for value in (upload, demo, parent, reuse)) != 1 or (
        demo and demo not in DEMOS
    ):
        raise ValueError("请选择一份上传文件或一首示例。")

    meta = {"format": target, "key": key}
    if parent or reuse:
        # 编辑和换格式都从已校验的母谱开始，避免重复识谱或把排版副本写回原谱。
        previous = job_directory(parent or reuse)
        state = read_json(previous / "state.json")
        if state.get("state") != "done":
            raise ValueError("上一个版本尚未完成。")
        prior = read_json(previous / "request.json")
        original = previous / "运行/master.musicxml"
        name = Path(prior["name"]).stem + ".musicxml"
        voicing = voicing or prior.get("voicing", "auto")
        meta["parent"] = parent or reuse
        optical = state["info"].get("optical")
        if optical:
            meta["optical"] = dict(
                optical, origin=optical.get("origin") or parent or reuse
            )
        if parent:
            meta["edit"] = requested_edit(previous, state, form)
    elif demo:
        name = DEMOS[demo]
        original = EXAMPLES / name
    else:
        original = upload
        # 名字只供显示和下载使用，真正的输入始终写到任务内的 source.<后缀>。
        basename = re.split(r"[/\\]", upload.filename)[-1]
        name = "".join(c for c in basename if c.isprintable())

    suffix = Path(name).suffix.lower()
    if suffix not in UPLOAD_SUFFIXES:
        raise ValueError("可上传图片、PDF、MIDI、MusicXML、ABC 或 Dolce .123 文件。")
    if companion and (
        not upload
        or suffix not in {".abc", ".123"}
        or Path(companion.filename).suffix.lower() != ".json"
    ):
        raise ValueError("记谱补充文件需为与文本谱同版的 notation.json。")
    if len(name) > 200:
        name = name[: 200 - len(suffix)] + suffix
    meta.update(name=name, suffix=suffix)
    if suffix in OPTICAL_SUFFIXES:
        meta["sourceKind"] = kind
        if kind != "numbered" and form.get("compareEdition") == "on":
            meta["compareEdition"] = True
    if voicing:
        meta["voicing"] = voicing
    return Submission(meta, original, companion or None)


def save_submission(job, submission):
    """state.json 最后落盘。恢复程序只接收输入与请求信息均已就绪的任务。"""
    for folder in ("输入", "输出", "运行/tmp", "运行/shm"):
        (job / folder).mkdir(mode=0o700, parents=True)
    source = job / "输入" / ("source" + submission.metadata["suffix"])
    if isinstance(submission.original, Path):
        shutil.copyfile(submission.original, source)
    else:
        save_upload(submission.original, source)
    if submission.companion:
        save_upload(submission.companion, job / "输入/notation.json")
    write_json(job / "request.json", submission.metadata)
    write_json(job / "state.json", {"state": "queued"})


@app.post("/api/jobs")
def submit():
    if request.headers.get("X-Scores-Client") != "web":
        return jsonify(error="请从工作台提交乐谱。"), 400
    if not slots.acquire(blocking=False):
        return jsonify(error="当前队列已满，稍候可用相同的文件再试。"), 429
    job = None
    submitted = False
    try:
        # 新安装或任务目录被移走时先建目录，再检查实际存放任务的数据卷。
        JOBS.mkdir(mode=0o700, parents=True, exist_ok=True)
        if shutil.disk_usage(JOBS).free < MIN_FREE_BYTES:
            return jsonify(error="任务卷可用空间不足 2 GiB，请腾出空间后重试。"), 507
        submission = parse_submission(request.form, request.files)
        # 只有独占创建成功后，才允许 finally 在提交失败时清理该目录。
        candidate = JOBS / uuid.uuid4().hex
        try:
            candidate.mkdir(mode=0o700)
        except FileExistsError:
            return jsonify(error="无法分配新任务目录，请重试。"), 503
        job = candidate
        save_submission(job, submission)
        pool.submit(process, job)
        submitted = True
        return jsonify(id=job.name), 202
    except FileNotFoundError:
        # 旧任务的状态可能还在，母谱或编辑索引已缺失。与下载接口采用相同语义。
        abort(404)
    except OSError as exc:
        # 空间预检后仍可能遇到其他写入或用户配额限制。
        if exc.errno in (errno.ENOSPC, errno.EDQUOT):
            return jsonify(error="任务卷空间或配额不足，请释放空间后重试。"), 507
        app.logger.error(
            "无法写入任务目录（%s，errno=%s）", type(exc).__name__, exc.errno
        )
        return jsonify(error="无法写入任务目录，请检查存储和读写权限。"), 503
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    finally:
        # 成功入队后由 process 归还名额。提前退出仅清理本次新建的目录。
        if not submitted:
            try:
                if job is not None and job.is_dir():
                    shutil.rmtree(job)
            finally:
                slots.release()


def job_directory(job_id):
    """外部只使用随机任务号，版本目录在服务端查找，兼容未重排的历史任务。"""
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        abort(404)
    folder = JOBS / job_id
    if not (folder / "state.json").is_file():
        abort(404)
    for version in (BUILD, *PREVIOUS_EDITIONS):
        edition = folder / "排版版本" / version
        if (edition / "state.json").is_file():
            return edition
    return folder


@app.get("/api/jobs/<job_id>")
def job_status(job_id):
    job = job_directory(job_id)
    state = read_json(job / "state.json")
    if state["state"] == "running" and (job / "运行/progress.json").is_file():
        state.update(read_json(job / "运行/progress.json"))
    meta = read_json(job / "request.json")
    return jsonify(
        id=job_id,
        name=meta["name"],
        format=meta["format"],
        parent=meta.get("parent"),
        **state,
    )


@app.get("/api/jobs/<job_id>/sheet/<int:page>")
def sheet(job_id, page):
    job = job_directory(job_id)
    state = read_json(job / "state.json")
    if (
        "editor" not in state.get("files", [])
        or not 1 <= page <= state["info"]["editorPages"]
    ):
        abort(404)
    return send_product(
        job / "输出/editor" / f"page-{page}.svg", mimetype="image/svg+xml"
    )


@app.get("/api/jobs/<job_id>/original-page/<int:page>")
def original_page(job_id, page):
    job = job_directory(job_id)
    state = read_json(job / "state.json")
    info = state.get("info", {}).get("optical", {})
    if state["state"] != "done" or not 1 <= page <= info.get("pages", 0):
        abort(404)
    origin = job_directory(info["origin"]) if info.get("origin") else job
    return send_product(
        origin / "运行/optical" / f"page-{page}.png", mimetype="image/png"
    )


@app.get("/api/jobs/<job_id>/staff-page/<int:page>")
def staff_page(job_id, page):
    job = job_directory(job_id)
    state = read_json(job / "state.json")
    if "page" not in state.get("files", []) or not 1 <= page <= len(
        state["info"].get("staffPages", [])
    ):
        abort(404)
    return send_product(job / "输出/五线谱分页" / f"{page}.png", mimetype="image/png")


@app.get("/api/jobs/<job_id>/file/<kind>")
def output(job_id, kind):
    job = job_directory(job_id)
    state = read_json(job / "state.json")
    if state["state"] != "done" or kind not in state["files"]:
        abort(404)
    meta = read_json(job / "request.json")
    if kind == "editor":
        return send_product(job / "输出/editor/index.json", mimetype="application/json")
    if kind == "abc-text":
        return send_product(job / "输出/ABC正文.txt", mimetype="text/plain")
    name = FORMATS[meta["format"]][0] if kind == "editable" else PREVIEWS[kind]
    download = kind == "editable" or request.args.get("download") == "1"
    return send_product(
        job / "输出" / name,
        as_attachment=download,
        download_name=Path(meta["name"]).stem + "-" + name,
    )


def listen_hosts():
    # 只有 Compose 的 Web 容器需要从容器网桥接收请求。
    # 宿主侧的端口映射仍固定在 127.0.0.1，原生启动只接受回环地址。
    if os.environ.get("SCORES_WORKER_SOCKET") == "/exchange/worker.sock" and (
        PROJECT == Path("/opt/scores")
    ):
        return ("127.0.0.1", "0.0.0.0")
    return ("127.0.0.1",)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", choices=listen_hosts(), default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18889)
    args = parser.parse_args()
    os.umask(0o077)
    if not all((EXAMPLES / name).is_file() for name in DEMOS.values()):
        sys.exit("请先运行 prepare.sh")
    os.environ["TMPDIR"] = str(RUNTIME / "tmp")
    recover()
    serve(
        app,
        host=args.host,
        port=args.port,
        threads=5,
        connection_limit=80,
        max_request_body_size=app.config["MAX_CONTENT_LENGTH"],
        channel_timeout=90,
        ident="SCORES",
        clear_untrusted_proxy_headers=True,
    )
