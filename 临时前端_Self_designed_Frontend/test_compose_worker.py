"""只在验收目录内测试离线调度、文件交接与故障清理，不连接已部署服务。"""

import json
import os
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import compose_worker as bridge
from settings import BUILD, DATA, FRONT

# 用独立子进程重现进度、完成和超时，不需要 Docker 或真实用户谱面。
FAKE_WORKER = """
import json, os, time, sys
from pathlib import Path
stage = Path(os.environ['SCORES_JOB_DIR'])
request = json.loads((stage / 'request.json').read_text())
assert Path.cwd() == stage / '运行'
assert 'SCORES_WORKER_SOCKET' not in os.environ
assert [f.name for f in (stage / '输入').iterdir()] == ['source.123']
Path('progress.json').write_text(json.dumps({'step': '正在验收'}))
if request['name'] == 'timeout':
    time.sleep(10)
if request['name'] == 'error':
    Path('result.json').write_text(json.dumps({'state':'failed', 'error':'谱面格式异常'}))
    sys.exit(0)
time.sleep(0.6)
Path('master.musicxml').write_text('<score-partwise/>')
out = stage / '输出/乐谱.123'
if request['name'] == 'symlink':
    out.symlink_to(stage / '输入/source.123')
else:
    out.write_bytes((stage / '输入/source.123').read_bytes())
Path('result.json').write_text(json.dumps({
    'state': 'done', 'files':['editable'], 'warnings':[],
    'info':{'renderVersion': request['build'], 'parts':1, 'bars':4}
}))
"""


class ComposeWorkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = DATA / "验收"
        scratch.mkdir(parents=True, exist_ok=True)
        temp = TemporaryDirectory(dir=scratch, prefix="ipc-")
        cls.addClassCleanup(temp.cleanup)
        cls.base = Path(temp.name)
        shared = cls.base / "exchange"
        shared.mkdir()
        cls.endpoint = shared / "worker.sock"
        (cls.base / "worker.py").write_text(FAKE_WORKER)
        cls.process = subprocess.Popen(
            [
                sys.executable,
                "-B",
                "-c",
                "import compose_worker as app; app.FRONT = app.ENDPOINT.parent.parent; "
                "app.CONVERSION_TIMEOUT = 2; app.serve(app.ENDPOINT)",
            ],
            cwd=FRONT,
            env=dict(os.environ, SCORES_WORKER_SOCKET=str(cls.endpoint)),
        )
        cls.addClassCleanup(cls.process.wait, timeout=5)
        cls.addClassCleanup(cls.process.terminate)
        for _ in range(100):
            if cls.endpoint.is_socket():
                return
            time.sleep(0.05)
        raise RuntimeError("本次验收的中转套接字未就绪")

    def setUp(self):
        self.job = self.base / self._testMethodName
        for child in ("输入", "运行", "输出"):
            (self.job / child).mkdir(parents=True)
        (self.job / "输入/source.123").write_text("%123-1.0\nK:1=D\n")
        (self.job / "输入/extra").write_text("不得发送")

    def submit(self, mode):
        request = {"name": mode, "suffix": ".123", "format": "123", "build": BUILD}
        (self.job / "request.json").write_text(json.dumps(request))
        return bridge.dispatch(self.job, self.endpoint, 2)

    def tearDown(self):
        self.assertEqual(list(self.endpoint.parent.iterdir()), [self.endpoint])

    def test_files_and_progress(self):
        self.assertEqual(self.submit("ok")["state"], "done")
        progress = json.loads((self.job / "运行/progress.json").read_bytes())
        self.assertEqual(progress, {"step": "正在验收"})
        self.assertEqual(
            (self.job / "输出/乐谱.123").read_bytes(),
            (self.job / "输入/source.123").read_bytes(),
        )

    def test_failed_and_invalid_results(self):
        self.assertEqual(
            self.submit("error"), {"state": "failed", "error": "谱面格式异常"}
        )
        with self.assertRaises(OSError):
            self.submit("symlink")
        self.assertFalse((self.job / "运行/master.musicxml").exists())
        self.assertEqual(list((self.job / "输出").iterdir()), [])

    def test_timeout(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.submit("timeout")
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(2)
            client.connect(str(self.endpoint))
            client.sendall(b"PING\n")
            self.assertEqual(client.recv(32), b"PONG\n")

    def test_regular_files_only(self):
        source = self.job / "输入/source.123"
        (self.job / "linked").symlink_to(source.parent)
        os.mkfifo(self.job / "pipe")
        with self.assertRaises(OSError):
            bridge.checked_bytes(self.job, "linked/source.123")
        with self.assertRaises(ValueError):
            bridge.checked_bytes(self.job, "pipe")
        with self.assertRaises(ValueError):
            bridge.checked_bytes(self.job, "输入/source.123", 2)
        os.link(source, self.job / "duplicate")
        with self.assertRaises(ValueError):
            bridge.checked_bytes(self.job, "duplicate")

    def test_editor_and_page_manifest(self):
        valid = bridge.valid_product
        self.assertTrue(valid("输出/乐谱.123", b"%123-1.0\nK:1=D\n"))
        self.assertFalse(valid("输出/乐谱.123", b"X:1\nK:D\n"))
        self.assertTrue(valid("运行/editor-map.json", b'{"scnote-0":[0,1]}'))
        self.assertFalse(valid("运行/editor-map.json", b'{"scnote-0":[-1]}'))
        self.assertTrue(valid("输出/editor/index.json", b'{"parts":[],"notes":[]}'))
        request = {"suffix": ".pdf", "format": "musicxml"}
        info = {
            "bars": 4,
            "parts": 1,
            "renderVersion": BUILD,
            "editorPages": 1,
            "staffPages": [1, 3],
            "optical": {"pages": 1},
        }
        result = {
            "info": info,
            "files": ["editable", "editor", "staff", "page"],
            "warnings": [],
        }
        names = list(bridge.products(result, request))
        self.assertIn("运行/editor-map.json", names)
        self.assertIn("输出/editor/page-1.svg", names)
        self.assertIn("输出/五线谱分页/2.png", names)
        self.assertNotIn("输出/五线谱分页/3.png", names)
        info["staffPages"] = ["../other"]
        with self.assertRaises(ValueError):
            list(bridge.products(result, request))
        info["staffPages"] = [1]
        info["optical"]["origin"] = "foreign"
        with self.assertRaises(ValueError):
            list(bridge.products(result, request))


if __name__ == "__main__":
    unittest.main()
