"""离线检查 HTTP 契约。仅写入本次测试目录，不排队真实任务，不读取历史谱。"""

import errno
import io
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import server
from settings import DATA
from werkzeug.datastructures import MultiDict


class WorkbenchAPI(unittest.TestCase):
    def setUp(self):
        scratch = DATA / "验收"
        scratch.mkdir(parents=True, exist_ok=True)
        work = TemporaryDirectory(dir=scratch, prefix="api-")
        self.addCleanup(work.cleanup)
        self.jobs = Path(work.name)
        self.client = server.app.test_client()
        self.enterContext(patch.object(server, "JOBS", self.jobs))
        self.enterContext(patch.object(server, "EXAMPLES", server.PROJECT / "示例"))
        self.enterContext(patch.object(server, "MIN_FREE_BYTES", 0))
        # 同步执行时只释放调度名额，保留提交阶段生成的请求和输入，便于断言。
        self.enterContext(
            patch.object(
                server.pool, "submit", side_effect=lambda *_: server.slots.release()
            )
        )

    def post(self, **form):
        data = {"format": "musicxml", **form}
        return self.client.post(
            "/api/jobs", data=data, headers={"X-Scores-Client": "web"}
        )

    def test_listen_hosts(self):
        local = ("127.0.0.1",)
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(server.listen_hosts(), local)
            os.environ["SCORES_WORKER_SOCKET"] = "/exchange/worker.sock"
            with patch.object(server, "PROJECT", Path("/home/user/SCORE")):
                self.assertEqual(server.listen_hosts(), local)
            with patch.object(server, "PROJECT", Path("/opt/scores")):
                self.assertEqual(server.listen_hosts(), (*local, "0.0.0.0"))

    def test_local_request_hosts(self):
        for host in ("localhost", "localhost:18890", "127.0.0.1:18889"):
            with self.subTest(host=host):
                result = self.client.get("/health", headers={"Host": host})
                self.assertEqual(result.status_code, 200)
        for host in ("example.org", "localhost.example.org:18889"):
            with self.subTest(host=host):
                headers = {"Host": host, "X-Scores-Client": "web"}
                self.assertEqual(self.client.get("/", headers=headers).status_code, 400)
                result = self.client.post(
                    "/api/jobs",
                    headers=headers,
                    data={"format": "musicxml", "demo": "key-d-g"},
                )
                self.assertEqual(result.status_code, 400)
        self.assertEqual(list(self.jobs.iterdir()), [])
        server.pool.submit.assert_not_called()

    def test_page_and_product_privacy_headers(self):
        job = self.jobs / self.post(demo="key-d-g").json["id"]
        server.write_json(
            job / "state.json",
            {
                "state": "done",
                "files": ["editable", "editor"],
                "info": {"editorPages": 1},
            },
        )
        (job / "输出/乐谱.musicxml").write_bytes(b"<score-partwise/>")
        editor = job / "输出/editor"
        editor.mkdir()
        (editor / "page-1.svg").write_bytes(b"<svg/>")
        url = f"/api/jobs/{job.name}"
        for path in (
            "/",
            "/assets/studio.js",
            url,
            url + "/file/editable",
            url + "/sheet/1",
        ):
            with self.subTest(path=path), self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)
                headers = response.headers
                self.assertTrue(response.cache_control.no_store)
                self.assertEqual(headers["Referrer-Policy"], "no-referrer")
                self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
                is_sheet = path.endswith("/sheet/1")
                self.assertEqual(
                    headers["X-Frame-Options"], "SAMEORIGIN" if is_sheet else "DENY"
                )
                self.assertIn(
                    "frame-ancestors 'self'" if is_sheet else "frame-ancestors 'none'",
                    headers["Content-Security-Policy"],
                )

    def test_only_one_example(self):
        self.assertEqual(server.DEMOS, {"key-d-g": "D-G.123"})
        self.assertEqual(self.client.get("/example-excerpt.png").status_code, 404)
        for old in [
            *(f"gold-{i:02}" for i in range(1, 11)),
            "midi-gold-02",
            "../D-G.123",
        ]:
            self.assertEqual(self.post(demo=old).status_code, 400)
        self.assertEqual(list(self.jobs.iterdir()), [])
        result = self.post(demo="key-d-g")
        self.assertEqual(result.status_code, 202)
        job = self.jobs / result.json["id"]
        self.assertEqual(
            (job / "输入/source.123").read_bytes(),
            (server.EXAMPLES / "D-G.123").read_bytes(),
        )
        self.assertEqual(
            self.client.get("/api/jobs/" + job.name).json["state"], "queued"
        )

    def test_rejected_request_leaves_no_files(self):
        self.assertEqual(self.client.post("/api/jobs").status_code, 400)
        for fields in [
            {},
            {"demo": "key-d-g", "source": (io.BytesIO(b"x"), "a.abc")},
            {"demo": "key-d-g", "format": "pdf"},
            {"demo": "key-d-g", "key": "unknown"},
            {"source": (io.BytesIO(b""), "source.abc")},
            {
                "source": (io.BytesIO(b"x"), "a.mid"),
                "notation": (io.BytesIO(b"{}"), "a.json"),
            },
            {"voicing": "unknown", "demo": "key-d-g"},
        ]:
            self.assertEqual(self.post(**fields).status_code, 400)
        repeated = MultiDict(
            [("format", "abc"), ("demo", "key-d-g"), ("demo", "key-d-g")]
        )
        response = self.client.post(
            "/api/jobs", data=repeated, headers={"X-Scores-Client": "web"}
        )
        self.assertEqual(response.status_code, 400)
        with patch.object(server, "MAX_FILE", 2):
            self.assertEqual(
                self.post(source=(io.BytesIO(b"abc"), "a.abc")).status_code, 413
            )
        with patch.object(server, "MIN_FREE_BYTES", 2**62):
            self.assertEqual(self.post(demo="key-d-g").status_code, 507)
        self.assertEqual(list(self.jobs.iterdir()), [])

    def test_original_name_is_not_a_path(self):
        result = self.post(
            source=(io.BytesIO(b"x"), r"..\path/to/file.PDF"),
            sourceKind="staff",
            compareEdition="on",
        )
        self.assertEqual(result.status_code, 202)
        job = self.jobs / result.json["id"]
        self.assertEqual((job / "输入/source.pdf").read_bytes(), b"x")
        info = server.read_json(job / "request.json")
        self.assertTrue(info["compareEdition"])
        self.assertEqual(info["name"], "file.PDF")
        self.assertEqual(
            self.client.get(f"/api/jobs/{job.name}/file/editable").status_code, 404
        )

    def test_failed_allocation_keeps_existing_job(self):
        job = self.jobs / self.post(demo="key-d-g").json["id"]
        original = (job / "输入/source.123").read_bytes()
        with patch.object(server.uuid, "uuid4") as new_id:
            new_id.return_value.hex = job.name
            reply = self.post(demo="key-d-g")
        self.assertEqual((job / "输入/source.123").read_bytes(), original)
        self.assertEqual(reply.status_code, 503)
        self.assertTrue(reply.json["error"])

    def test_upload_creates_missing_storage(self):
        root = self.jobs / "空白副本" / "任务"
        sample = (server.EXAMPLES / "D-G.123").read_bytes()
        with patch.object(server, "JOBS", root):
            reply = self.post(source=(io.BytesIO(sample), "转调 练习.123"))
        self.assertEqual(reply.status_code, 202)
        job = root / reply.json["id"]
        self.assertEqual((job / "输入/source.123").read_bytes(), sample)
        for path in ("输出", "运行/tmp", "运行/shm"):
            self.assertTrue((job / path).is_dir())

    def test_storage_error_preserves_existing_files_and_allows_retry(self):
        occupied = self.jobs / "已占用"
        occupied.write_bytes(b"keep")
        with (
            patch.object(server, "JOBS", occupied),
            self.assertLogs(server.app.logger) as log,
        ):
            self.assertEqual(self.post(demo="key-d-g").status_code, 503)
        self.assertNotIn(str(occupied), "\n".join(log.output))
        self.assertEqual(occupied.read_bytes(), b"keep")
        with patch.object(server, "write_json", side_effect=OSError(errno.ENOSPC, "")):
            self.assertEqual(self.post(demo="key-d-g").status_code, 507)
        self.assertEqual(list(self.jobs.iterdir()), [occupied])
        self.assertEqual(self.post(demo="key-d-g").status_code, 202)

    def test_recover_skips_invalid_state(self):
        for i, bad in enumerate(([], {"state": []})):
            folder = self.jobs / f"{i:032x}"
            folder.mkdir()
            server.write_json(folder / "state.json", bad)
        valid = self.jobs / self.post(demo="key-d-g").json["id"]
        server.pool.submit.reset_mock()
        with self.assertLogs(server.app.logger, "ERROR"):
            server.recover()
        server.pool.submit.assert_called_once_with(server.process, valid)

    def test_edit_checks_original_version_and_missing_files(self):
        job = self.jobs / self.post(demo="key-d-g").json["id"]
        server.write_json(
            job / "state.json",
            {
                "state": "done",
                "files": ["editor"],
                "info": {"renderVersion": server.BUILD},
            },
        )
        index = job / "输出/editor/index.json"
        index.parent.mkdir()
        server.write_json(index, {"notes": [{"actions": ["octave-up"]}]})
        server.write_json(job / "运行/editor-map.json", {"scnote-0": [0]})
        master = job / "运行/master.musicxml"
        master.write_bytes(b"master")
        edit = {"parent": job.name, "note": "scnote-0", "operation": "octave-up"}
        self.assertEqual(self.post(**edit, renderVersion="old").status_code, 409)
        self.assertEqual(self.post(**edit).status_code, 409)
        index.unlink()
        self.assertEqual(self.post(**edit, renderVersion=server.BUILD).status_code, 404)
        master.unlink()
        self.assertEqual(self.post(**{"from": job.name}).status_code, 404)
        self.assertEqual(list(self.jobs.iterdir()), [job])

    def test_previous_edition_and_stale_edit(self):
        # 以本地构造的最小版本重现旧任务重新排版。两个母谱位置对应同一延音链。
        job = self.jobs / self.post(demo="key-d-g").json["id"]
        version = server.PREVIOUS_EDITIONS[0]
        edition = job / "排版版本" / version
        for folder in ("运行", "输出/editor"):
            (edition / folder).mkdir(parents=True)
        server.write_json(
            edition / "request.json", server.read_json(job / "request.json")
        )
        server.write_json(
            edition / "state.json",
            {
                "state": "done",
                "files": ["editor", "staff"],
                "info": {"renderVersion": version},
            },
        )
        server.write_json(edition / "运行/editor-map.json", {"scnote-0": [0, 1]})
        server.write_json(
            edition / "输出/editor/index.json", {"notes": [{"actions": ["octave-up"]}]}
        )
        (edition / "运行/master.musicxml").write_bytes(b"master")
        self.assertEqual(
            self.client.get(f"/api/jobs/{job.name}/file/staff").status_code, 404
        )
        edit = {"parent": job.name, "note": "scnote-0", "operation": "octave-up"}
        self.assertEqual(self.post(**edit).status_code, 409)
        self.assertEqual(
            self.post(
                **dict(edit, operation="sound"), renderVersion=version
            ).status_code,
            400,
        )
        result = self.post(**edit, renderVersion=version)
        self.assertEqual(result.status_code, 202)
        new = self.jobs / result.json["id"]
        self.assertEqual(server.read_json(new / "request.json")["edit"]["refs"], [0, 1])
        self.assertEqual((new / "输入/source.musicxml").read_bytes(), b"master")
        self.assertEqual(self.post(**{"from": job.name}, format="abc").status_code, 202)


if __name__ == "__main__":
    unittest.main()
