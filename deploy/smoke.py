"""从容器内经 HTTP 验收本机工作台。只上传内置示例和合成文件，保留测试任务。"""

import argparse
import io
import json
import os
import re
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory

import mido

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "临时前端_Self_designed_Frontend"))
from settings import BUILD, DATA, EXPERIMENT, FORMATS, JOBS, OPTICAL_TIMEOUT, PREVIEWS

sys.path.insert(0, str(EXPERIMENT))
from audit import xml_value
from editor_pdf import editor_pdf
from verify_display import performance


def multipart(fields, source):
    """所有字段名和文件名都由本脚本提供。乐谱正文和二进制输入原样传输。"""
    boundary = uuid.uuid4().hex
    body = bytearray()
    for name, value in fields.items():
        body.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode()
        )
    if source:
        filename, payload = source
        body.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="source"; '
            f'filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()
        )
        body.extend(payload)
        body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode())
    return body, {
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "X-Scores-Client": "web",
    }


def is_png(data):
    return data.startswith(b"\x89PNG\r\n\x1a\n") and data.endswith(b"IEND\xaeB`\x82")


def verify_storage(job_id, target, source, files):
    """仅检查本次新建的任务，核对上传原件、母谱和下载字节。"""
    job = JOBS / job_id
    assert json.loads((job / "state.json").read_bytes())["state"] == "done"
    if source:
        suffix = Path(source[0]).suffix.lower()
        assert (job / "输入" / ("source" + suffix)).read_bytes() == source[1], (
            "持久卷中的原件与上传内容不一致"
        )
    assert ET.parse(job / "运行/master.musicxml").getroot().tag == "score-partwise"
    expected = {
        **PREVIEWS,
        "editable": FORMATS[target][0],
        "editor": "editor/index.json",
    }
    for kind, filename in expected.items():
        assert (job / "输出" / filename).read_bytes() == files[kind], (
            f"下载的 {kind} 与保存的成品不一致"
        )


class Workbench:
    def __init__(self, port):
        self.port = port

    def request(self, path, body=None, headers=None):
        # 直连容器内回环地址，避免代理、重定向或误发给其他工作台。
        connection = HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            method = "POST" if body is not None else "GET"
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            data = response.read()
            if response.status != (202 if body is not None else 200) or not data:
                resource = re.sub(r"/[0-9a-f]{32}", "/{id}", path)
                raise RuntimeError(
                    f"{method} {resource} 返回 HTTP {response.status}，未取得有效结果"
                )
            return data
        finally:
            connection.close()

    def submit(self, label, target="musicxml", source=None, **fields):
        print(label, flush=True)
        body, headers = multipart(dict(fields, format=target), source)
        job_id = json.loads(self.request("/api/jobs", body, headers))["id"]
        assert re.fullmatch("[0-9a-f]{32}", job_id), "任务号格式不符"
        url = "/api/jobs/" + job_id
        deadline = time.monotonic() + OPTICAL_TIMEOUT + 30
        while True:
            status = json.loads(self.request(url))
            if status["state"] == "done":
                break
            if status["state"] not in {"queued", "running"}:
                raise RuntimeError(status.get("error", "转换异常退出"))
            if time.monotonic() >= deadline:
                raise TimeoutError("任务未在预期时间内完成")
            time.sleep(0.5)

        info = status["info"]
        for warning in status.get("warnings", []):
            print("  ", warning, flush=True)
        kinds = ["editable", "staff", "page", "numbered", "editor"]
        assert set(kinds) <= set(status["files"]), "成品或预览缺失"
        files = {k: self.request(f"{url}/file/{k}") for k in kinds}
        assert files["staff"].startswith(b"%PDF-") and files["staff"].rstrip().endswith(
            b"%%EOF"
        )
        assert is_png(files["page"]) and is_png(self.request(f"{url}/staff-page/1"))
        assert json.loads(files["editor"])["notes"], "编辑索引没有音符"
        for svg in (files["numbered"], self.request(f"{url}/sheet/1")):
            assert ET.fromstring(svg).tag.endswith("svg"), "谱面 SVG 不可读"
        if target in ("musicxml", "jianpu"):
            assert ET.fromstring(files["editable"]).tag == "score-partwise"
        elif target == "abc":
            assert b"X:" in self.request(f"{url}/file/abc-text")
            assert b"X:" in files["editable"]
        elif target == "123":
            assert b"K:1=" in files["editable"]
        if source and source[0].endswith((".pdf", ".png")):
            expected = "staff" if source[0].endswith(".pdf") else "numbered"
            assert info["optical"]["kind"] == expected, "识谱分支不符"
            assert is_png(self.request(f"{url}/original-page/1"))
        verify_storage(job_id, target, source, files)
        return job_id, files


def polyphony():
    """低音持续 4 拍，高音每拍更换，两个声部共用一条 MIDI 轨。"""
    midi = mido.MidiFile(type=0, ticks_per_beat=480)
    track = midi.add_track()
    track.append(mido.MetaMessage("key_signature", key="D"))
    track.append(mido.MetaMessage("time_signature", numerator=4, denominator=4))
    track.append(mido.Message("note_on", note=50, velocity=64))
    for pitch in [62, 64, 66, 69]:
        track.append(mido.Message("note_on", note=pitch, velocity=72))
        track.append(mido.Message("note_off", note=pitch, time=480))
    track.append(mido.Message("note_off", note=50))
    stream = io.BytesIO()
    midi.save(file=stream)
    return stream.getvalue()


def numbered_png(svg):
    # 仅读取本轮下载的简谱，复用编辑器排版，禁止从历史任务目录取样。
    stage = DATA / "验收"
    stage.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=stage, prefix="smoke-") as temp:
        folder = Path(temp)
        (folder / "page-1.svg").write_bytes(svg)
        editor_pdf(folder, 1, folder / "score.pdf")
        subprocess.run(
            [
                "pdftoppm",
                "-singlefile",
                "-scale-to",
                "2200",
                "-png",
                "score.pdf",
                "score",
            ],
            cwd=folder,
            check=True,
            timeout=90,
            env=dict(os.environ, TMPDIR=temp),
        )
        return (folder / "score.png").read_bytes()


def pitches(xml):
    return [
        (p.findtext("step"), p.findtext("alter", "0"), p.findtext("octave"))
        for p in ET.fromstring(xml).iter("pitch")
    ]


def verify_reading(job, original):
    """从真实任务的母谱核对音高、节拍位置、时值和调号变化，与导出的目标格式无关。"""
    actual = (JOBS / job / "运行/master.musicxml").read_bytes()
    assert pitches(actual) == pitches(original), "四小节转调练习的音高或八度不一致"
    expected, _ = performance(io.BytesIO(original))
    found, _ = performance(io.BytesIO(actual))
    assert sorted(event[-3:] for event in found.elements()) == sorted(
        event[-3:] for event in expected.elements()
    ), "回读音符的起止拍不一致"
    bars = ET.fromstring(actual).findall("part/measure")
    fifths = None
    keys = []
    for bar in bars:
        fifths = bar.findtext("attributes/key/fifths", fifths)
        keys.append(fifths)
    assert keys == ["2", "2", "1", "1"], "应当在第 3 小节从 D 调转到 G 调"
    print("调号、16 个音符的音高、八度和起止拍均与练习原谱一致。")


def verify(client):
    health = json.loads(client.request("/health"))
    assert health["service"] == "SCORES" and health["version"] == BUILD
    assert b"SCORES" in client.request("/") and client.request("/assets/studio.js")
    job, demo = client.submit("内置转调练习", demo="key-d-g")
    master = demo["editable"]
    notes = pitches(master)
    assert notes[0] == ("D", "0", "4") and notes[8] == ("G", "0", "4")
    _, edited = client.submit(
        "下移第 3 小节首音并复查原谱",
        parent=job,
        renderVersion=BUILD,
        note="scnote-8",
        operation="octave-down",
    )
    assert pitches(edited["editable"]) == notes[:8] + [("G", "0", "3")] + notes[9:]
    assert client.request(f"/api/jobs/{job}/file/editable") == master

    for fmt, filename in (
        ("abc", "out.abc"),
        ("123", "out.123"),
        ("jianpu", "out.musicxml"),
    ):
        _, converted = client.submit(f"母谱 → {fmt}", fmt, ("score.musicxml", master))
        _, restored = client.submit(
            f"{fmt} → 母谱", source=(filename, converted["editable"])
        )
        assert xml_value(ET.fromstring(master)) == xml_value(
            ET.fromstring(restored["editable"])
        )

    _, midi = client.submit(
        "双声部 MIDI", source=("example.mid", polyphony()), voicing="separate"
    )
    events, _ = performance(io.BytesIO(midi["editable"]))
    played = sorted(
        (pitch[1], start, end) for *_, pitch, start, end in events.elements()
    )
    assert played == [(50, 0, 4), (62, 0, 1), (64, 1, 2), (66, 2, 3), (69, 3, 4)]

    # 浏览器通常没有乐谱字体，变音记号必须能独立显示。
    svg = ET.fromstring(demo["numbered"])
    signs = [node.get("data-smufl") for node in svg.iter() if node.get("data-smufl")]
    assert {"ED60", "ED61", "ED62"} <= set(signs), "降、还原、升记号没有完整转为路径"
    pdf_job, _ = client.submit("五线谱 PDF → 简谱", "123", ("staff.pdf", demo["staff"]))
    verify_reading(pdf_job, master)
    png_job, _ = client.submit(
        "简谱 PNG → 五线谱", source=("numbered.png", numbered_png(demo["numbered"]))
    )
    verify_reading(png_job, master)
    print(f"SCORES {BUILD} 上传、转换、持久卷和下载内容验证完成。")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("验收命令不能使用 -O 跳过断言。")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18889)
    args = parser.parse_args()
    os.umask(0o077)
    verify(Workbench(args.port))
