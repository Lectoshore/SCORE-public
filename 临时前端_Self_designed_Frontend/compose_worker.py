"""Compose 离线转谱。Unix 套接字只传任务编号和完成信号，中转卷只保留在途文件。"""

import fcntl
import json
import logging
import os
import re
import select
import shutil
import signal
import socket
import stat
import subprocess
import sys
import time
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory

from settings import (
    BUILD,
    CONVERSION_TIMEOUT,
    EXPERIMENT,
    FORMATS,
    FRONT,
    MAX_FILE,
    OPTICAL_TIMEOUT,
    PREVIEWS,
    PROJECT,
)

sys.path.insert(0, str(EXPERIMENT))
from optical_input import MAX_PAGES, SUFFIXES

ENDPOINT = Path(os.environ.get("SCORES_WORKER_SOCKET", "/exchange/worker.sock"))
TOKEN = re.compile(r"job-[0-9a-f]{12}")
INPUTS = SUFFIXES | {".mid", ".midi", ".abc", ".123", ".xml", ".musicxml"}
MIB = 1024 * 1024


def checked_bytes(folder, name, limit=2 * MIB):
    """逐级打开目录，拒绝软链、硬链和设备文件。阻止目录被替换后跨卷取文件。"""
    parts = Path(name).parts
    if not parts or Path(name).is_absolute() or ".." in parts:
        raise ValueError("中转文件名不合法")
    flags = os.O_RDONLY | os.O_NOFOLLOW
    parent = os.open(folder, flags | os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=parent)
            os.close(parent)
            parent = child
        fd = os.open(parts[-1], flags | os.O_NONBLOCK, dir_fd=parent)
    finally:
        os.close(parent)
    try:
        meta = os.fstat(fd)
        if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_size > limit:
            raise ValueError("中转文件类型或大小异常")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(meta.st_size + 1)
        if len(data) != meta.st_size:
            raise ValueError("中转文件尚未写完")
        return data
    finally:
        os.close(fd)


def request_data(folder):
    request = json.loads(checked_bytes(folder, "request.json"))
    if request["suffix"] not in INPUTS or request["format"] not in FORMATS:
        raise ValueError("任务格式异常")
    return request


def products(result, request):
    """由工作台的固定文件名和页数生成清单，绝不采用子进程传回的路径。"""
    files = set(result["files"])
    info = result["info"]
    if (
        "editable" not in files
        or files - {"editable", "staff", "numbered", "page", "editor", "abc-text"}
        or ("staff" in files) != ("page" in files)
        or ("abc-text" in files) != (request["format"] == "abc")
        or info["renderVersion"] != BUILD
        or not 1 <= info["parts"] <= 64
        or not isinstance(info["bars"], int)
        or not isinstance(result["warnings"], list)
        or not all(isinstance(item, str) for item in result["warnings"])
    ):
        raise ValueError("任务结果清单异常")
    yield "运行/master.musicxml"
    yield "输出/" + FORMATS[request["format"]][0]
    for kind, filename in PREVIEWS.items():
        if kind in files:
            yield "输出/" + filename
    if "abc-text" in files:
        yield "输出/ABC正文.txt"
    if "editor" in files:
        if not 1 <= info["editorPages"] <= 320:
            raise ValueError("编辑页数异常")
        yield "运行/editor-map.json"
        yield "输出/editor/index.json"
        for page in range(1, info["editorPages"] + 1):
            yield f"输出/editor/page-{page}.svg"
    if "staff" in files:
        pages = info["staffPages"]
        if (
            not isinstance(pages, list)
            or not 1 <= len(pages) <= 320
            or not all(type(n) is int and 1 <= n <= 320 for n in pages)
        ):
            raise ValueError("预览页数异常")
        for page in range(1, len(pages) + 1):
            yield f"输出/五线谱分页/{page}.png"
    # 编辑产生的子任务沿用原页。离线端不能把链接改指其他历史任务。
    optical = info.get("optical", {})
    if optical.get("origin") != request.get("optical", {}).get("origin"):
        raise ValueError("原页来源异常")
    if request["suffix"] in SUFFIXES:
        if not 1 <= optical["pages"] <= MAX_PAGES:
            raise ValueError("原页页数异常")
        for page in range(1, optical["pages"] + 1):
            yield f"运行/optical/page-{page}.png"


def receive(job, stage, request):
    result = json.loads(checked_bytes(stage, "运行/result.json"))
    if result["state"] == "failed":
        error = result["error"]
        if not isinstance(error, str) or not 1 <= len(error) <= 240:
            raise ValueError("错误信息异常")
        result = {"state": "failed", "error": error}
    elif result["state"] == "done":
        if set(result) != {"state", "files", "info", "warnings"}:
            raise ValueError("任务响应字段异常")
        # 先在持久卷内验收全套文件。全部通过再替换，调用方最后发布 done。
        with TemporaryDirectory(dir=job, prefix=".receive-") as temp:
            staged = []
            remaining = 768 * MIB
            for name in products(result, request):
                data = checked_bytes(stage, name, min(128 * MIB, remaining))
                remaining -= len(data)
                if not data or not valid_product(name, data):
                    raise ValueError("成品类型不符合预期")
                item = Path(temp) / name
                item.parent.mkdir(parents=True, exist_ok=True)
                item.write_bytes(data)
                staged.append((item, job / name))
            for item, dest in staged:
                dest.parent.mkdir(parents=True, exist_ok=True)
                item.replace(dest)
    else:
        raise ValueError("未知的任务状态")
    (job / "运行/result.json").write_text(json.dumps(result, ensure_ascii=False))
    return result


def valid_product(name, data):
    # 不在联网容器里重新解析不可信的复杂谱面。结构校验和回读在离线端完成。
    match Path(name).suffix:
        case ".pdf":
            return data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF")
        case ".png":
            return data.startswith(b"\x89PNG\r\n\x1a\n") and data.endswith(
                b"IEND\xaeB`\x82"
            )
        case ".musicxml":
            return b"<score-partwise" in data[:8192] and b"<!ENTITY" not in data
        case ".svg":
            return b"<svg" in data[:4096] and b"<!ENTITY" not in data
        case ".json":
            value = json.loads(data)
            if not isinstance(value, dict):
                return False
            if name == "运行/editor-map.json":
                return all(
                    re.fullmatch(r"scnote-[0-9]+", note)
                    and isinstance(refs, list)
                    and all(type(i) is int and i >= 0 for i in refs)
                    for note, refs in value.items()
                )
            return isinstance(value.get("notes"), list) and isinstance(
                value.get("parts"), list
            )
        case ".123":
            return data.decode("utf-8-sig").startswith("%123-1.0")
        case ".abc" | ".txt":
            return any(
                row.startswith("X:") for row in data.decode("utf-8").splitlines()
            )
        case _:
            return False


def dispatch(job, endpoint, limit):
    """仅 Web 进程调用。中转目录与用户任务号无关，断线后同样回收。"""
    request = request_data(job)
    code = "job-" + uuid.uuid4().hex[:12]
    stage = endpoint.parent / code
    stage.mkdir(mode=0o700)
    try:
        (stage / "输入").mkdir()
        (stage / "request.json").write_text(json.dumps(request, ensure_ascii=False))
        source = "输入/source" + request["suffix"]
        (stage / source).write_bytes(checked_bytes(job, source, 48 * MIB))
        if (job / "输入/notation.json").exists():
            other = "输入/notation.json"
            (stage / other).write_bytes(checked_bytes(job, other, MAX_FILE))
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(5)
            client.connect(str(endpoint))
            client.sendall((code + "\n").encode())
            deadline = time.monotonic() + limit + 15
            previous = None
            while not select.select([client], [], [], 0.4)[0]:
                if time.monotonic() > deadline:
                    raise subprocess.TimeoutExpired("compose_worker", limit)
                try:
                    step = json.loads(checked_bytes(stage, "运行/progress.json", 4096))[
                        "step"
                    ]
                except FileNotFoundError:
                    continue
                if not isinstance(step, str) or len(step) > 200:
                    raise ValueError("任务进度异常")
                if previous != step:
                    pending = job / "运行/progress.new"
                    pending.write_text(json.dumps({"step": step}, ensure_ascii=False))
                    pending.replace(job / "运行/progress.json")
                    previous = step
            with client.makefile("rb") as stream:
                answer = stream.readline(32)
        try:
            log = checked_bytes(stage, "运行/worker.log", 8 * MIB)
            (job / "运行/worker.log").write_bytes(log)
        except FileNotFoundError:
            pass
        if answer == b"TIMEOUT\n":
            raise subprocess.TimeoutExpired("compose_worker", limit)
        if answer != b"OK\n":
            raise RuntimeError("离线工作进程未成功返回")
        return receive(job, stage, request)
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def execute(stage, connection):
    """仅离线容器调用。独占创建运行目录，重复提交同一编号会失败。"""
    request = request_data(stage)
    suffix = request["suffix"]
    if not checked_bytes(stage, "输入/source" + suffix, 48 * MIB):
        raise ValueError("中转输入为空")
    if (stage / "输入/notation.json").exists():
        checked_bytes(stage, "输入/notation.json", MAX_FILE)
    limit = OPTICAL_TIMEOUT if suffix in SUFFIXES else CONVERSION_TIMEOUT
    run = stage / "运行"
    run.mkdir()
    (run / "tmp").mkdir()
    (stage / "输出").mkdir()
    env = {
        "PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "TZ": "Asia/Shanghai",
        "PYTHONNOUSERSITE": "1",
        "HOME": str(run),
        "TMPDIR": str(run / "tmp"),
        "XDG_CACHE_HOME": str(run / "cache"),
        "XDG_CONFIG_HOME": str(run / "config"),
        "XDG_DATA_HOME": str(run / "data"),
        "SCORES_DOLCE_RUNTIME": str(PROJECT / ".conda/tools/dolce-runtime"),
        "SCORES_JOB_DIR": str(stage),
        "QT_QUICK_BACKEND": "software",
        "QT_OPENGL": "software",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
    }
    with (run / "worker.log").open("xb") as log:
        process = subprocess.Popen(
            [sys.executable, "-B", FRONT / "worker.py"],
            cwd=run,
            env=env,
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
        deadline = time.monotonic() + limit
        try:
            while process.poll() is None:
                if time.monotonic() >= deadline:
                    return b"TIMEOUT\n"
                if select.select([connection], [], [], 0.2)[0]:
                    raise ConnectionAbortedError("Web 端已断开或重复发送命令")
            return b"OK\n" if process.returncode == 0 else b"ERROR\n"
        finally:
            # 包括超时和断线，清理同组的 Java、排版进程和其他子进程。
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()


def serve(endpoint):
    # 每个中转卷仅允许一个串行工作进程。重启时不重新执行上轮遗留文件。
    root = endpoint.parent
    lock = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if endpoint.is_socket():
            endpoint.unlink()
        for entry in root.iterdir():
            if (
                TOKEN.fullmatch(entry.name)
                and not entry.is_symlink()
                and entry.is_dir()
            ):
                shutil.rmtree(entry)
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            listener.bind(str(endpoint))
            listener.listen(2)
            print("SCORES 离线工作进程就绪", flush=True)
            while True:
                connection, _ = listener.accept()
                with connection:
                    connection.settimeout(5)
                    stage = None
                    try:
                        with connection.makefile("rb") as stream:
                            line = stream.readline(32)
                        if line == b"PING\n":
                            connection.sendall(b"PONG\n")
                            continue
                        code = line.removesuffix(b"\n").decode("ascii")
                        if not TOKEN.fullmatch(code) or not line.endswith(b"\n"):
                            raise ValueError("无效任务编号")
                        stage = root / code
                        connection.sendall(execute(stage, connection))
                    except (ConnectionError, TimeoutError):
                        if stage is not None:
                            shutil.rmtree(stage, ignore_errors=True)
                    except Exception:
                        logging.exception("离线任务处理失败")
                        try:
                            connection.sendall(b"ERROR\n")
                        except OSError:
                            pass
    finally:
        os.close(lock)


if __name__ == "__main__":
    os.umask(0o077)
    serve(ENDPOINT)
