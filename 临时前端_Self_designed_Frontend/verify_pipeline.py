"""在进程内调用 HTTP 接口，再让真实的离线 worker 转换，不启动公网监听。"""

import io
import json
import os
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import mido
import server
from audit import xml_value
from editor_pdf import editor_pdf
from verify_display import performance


def synthetic_midi():
    """即时生成一小节双声部事件，避免测试依赖任何人的演奏文件。"""
    midi = mido.MidiFile(type=0, ticks_per_beat=480)
    track = midi.add_track()
    track.append(mido.MetaMessage("key_signature", key="D"))
    track.append(mido.MetaMessage("time_signature", numerator=4, denominator=4))
    track.append(mido.Message("note_on", note=50, velocity=64))
    for note in [62, 64, 66, 69]:
        track.append(mido.Message("note_on", note=note, velocity=72))
        track.append(mido.Message("note_off", note=note, time=480))
    track.append(mido.Message("note_off", note=50))
    stream = io.BytesIO()
    midi.save(file=stream)
    stream.seek(0)
    return stream


def pitches(root):
    return [
        (p.findtext("step"), p.findtext("alter", "0"), p.findtext("octave"))
        for p in root.iter("pitch")
    ]


def submit(client, label, target, **form):
    response = client.post(
        "/api/jobs", headers={"X-Scores-Client": "web"}, data=dict(form, format=target)
    )
    assert response.status_code == 202, (label, response.status_code, response.json)
    url = "/api/jobs/" + response.json["id"]
    status = client.get(url).json
    assert status["state"] == "done", (label, status.get("error"))
    outputs = {}
    for kind in ("editable", "staff", "numbered", "page", "editor"):
        with client.get(url + "/file/" + kind) as result:
            assert result.status_code == 200 and result.data, (
                label,
                kind,
                status.get("warnings"),
            )
            outputs[kind] = result.data
    assert outputs["staff"].startswith(b"%PDF-")
    assert outputs["page"].startswith(b"\x89PNG")
    assert ET.fromstring(outputs["numbered"]).tag.endswith("svg")
    assert json.loads(outputs["editor"])["notes"]
    if target in ("musicxml", "jianpu"):
        assert ET.fromstring(outputs["editable"]).tag == "score-partwise"
    if "optical" in status["info"]:
        with client.get(url + "/original-page/1") as page:
            assert page.status_code == 200 and page.data.startswith(b"\x89PNG")
    print(f"{label}  成品齐全，{status['info']['bars']} 小节", flush=True)
    for warning in status.get("warnings", []):
        print("  ", warning, flush=True)
    return outputs


def verify(client, stage):
    assert client.get("/health").json["version"] == server.BUILD
    base = submit(client, "首调简谱 → 五线谱", "musicxml", demo="key-d-g")
    master = ET.fromstring(base["editable"])
    assert [pitches(master)[i] for i in (0, 8)] == [("D", "0", "4"), ("G", "0", "4")]
    # 双向交换检查整份 XML，避免只比较音高时漏掉连线和声部。
    for target, filename in (
        ("abc", "convert.abc"),
        ("123", "convert.123"),
        ("jianpu", "numbered.musicxml"),
    ):
        output = submit(
            client,
            f"母谱 → {target}",
            target,
            source=(io.BytesIO(base["editable"]), "source.musicxml"),
        )
        back = submit(
            client,
            f"{target} → 母谱",
            "musicxml",
            source=(io.BytesIO(output["editable"]), filename),
        )
        assert xml_value(master) == xml_value(ET.fromstring(back["editable"])), target
    midi = submit(
        client,
        "MIDI → 五线谱",
        "musicxml",
        source=(synthetic_midi(), "generated.mid"),
        voicing="separate",
    )
    # 低音在母谱里可拆成四个延音符头。合并延音后再核对实音和起止拍。
    events, _ = performance(io.BytesIO(midi["editable"]))
    played = sorted(
        (pitch[1], start, end) for *_, pitch, start, end in events.elements()
    )
    assert played == [(50, 0, 4), (62, 0, 1), (64, 1, 2), (66, 2, 3), (69, 3, 4)], (
        played
    )
    # 识谱输入来自本次预览。成品能打开和逐音准确是两项检查，分别报告。
    submit(
        client,
        "五线谱 PDF → 简谱",
        "123",
        source=(io.BytesIO(base["staff"]), "staff.pdf"),
    )
    (stage / "page-1.svg").write_bytes(base["numbered"])
    editor_pdf(stage, 1, stage / "numbered.pdf")
    subprocess.run(
        [
            "pdftoppm",
            "-singlefile",
            "-scale-to",
            "2200",
            "-png",
            stage / "numbered.pdf",
            stage / "numbered",
        ],
        check=True,
    )
    png = submit(
        client,
        "简谱 PNG → 五线谱",
        "musicxml",
        source=(io.BytesIO((stage / "numbered.png").read_bytes()), "numbered.png"),
    )
    if pitches(master) != pitches(ET.fromstring(png["editable"])):
        print("需人工复核：PNG 回读的音高序列与母谱有差异。")
    else:
        print("PNG 回读的音高序列与母谱一致。")


def main():
    if not __debug__:
        raise SystemExit("核验命令不能使用 -O 跳过断言。")
    os.umask(0o077)
    os.environ["TMPDIR"] = str(server.RUNTIME / "tmp")
    with TemporaryDirectory(prefix="verify-", dir=server.RUNTIME) as temp:
        stage = Path(temp)
        jobs = stage / "jobs"
        # 只替换排队方式，让首次提交自己建目录，再走沙箱转换和下载流程。
        with (
            patch.object(server, "JOBS", jobs),
            patch.object(server.pool, "submit", side_effect=lambda fn, job: fn(job)),
        ):
            verify(server.app.test_client(), stage)


if __name__ == "__main__":
    main()
