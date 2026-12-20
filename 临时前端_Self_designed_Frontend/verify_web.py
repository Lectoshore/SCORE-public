"""从浏览器提交上传和内置示例，回读母谱、编辑映射及下载内容。"""

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from settings import DATA, EXAMPLES, EXPERIMENT, JOBS, PROJECT

sys.path.insert(0, str(PROJECT / ".conda/tools/browser-test"))
sys.path.insert(0, str(EXPERIMENT))
from audit import xml_value
from convert_score import convert
from playwright.sync_api import expect, sync_playwright
from verify_display import performance

TIMEOUT_MS = 45_000


def score(job):
    return JOBS / job / "运行/master.musicxml"


def assert_pitch_only(before, after, indices, step=None, octave_delta=0):
    # 用新音高替换预期会变化的节点，再确认其余母谱结构完全不动。
    old, new = ET.parse(score(before)).getroot(), ET.parse(score(after)).getroot()
    a, b = list(old.iter("note")), list(new.iter("note"))
    assert len(a) == len(b)
    for i in indices:
        p, q = a[i].find("pitch"), b[i].find("pitch")
        assert p is not None and q is not None
        assert q.findtext("step") == (step or p.findtext("step"))
        assert int(q.findtext("octave")) == int(p.findtext("octave")) + octave_delta
        position = list(a[i]).index(p)
        a[i].remove(p)
        a[i].insert(position, q)
    assert xml_value(old) == xml_value(new)


def check_key_history(page, ids):
    """指定全曲 C 后回退，重新导出时必须保留练习的 D → G 调号。"""
    key = page.locator("#key-choice")
    key.select_option("C")
    page.locator("#run").click()
    expect(page.locator("#previous")).to_be_visible()
    ids["manual_key"] = page.url.split("#job=")[1]
    manual = ET.parse(score(ids["manual_key"]))
    assert {n.text for n in manual.findall(".//key/fifths")} == {"0"}

    # 仅拦截一次换格式提交。请求被拒绝时原成品和回退入口仍须可用。
    download = page.locator("#downloads a").first
    previous_file = download.get_attribute("href")
    page.route(
        "**/api/jobs",
        lambda route: route.fulfill(status=503, json={"error": "模拟队列繁忙"}),
        times=1,
    )
    page.locator('input[value="abc"]').check()
    page.locator("#run").click()
    expect(page.locator("#warning")).to_contain_text("模拟队列繁忙")
    expect(download).to_be_visible()
    expect(download).to_have_attribute("href", previous_file)
    expect(page.locator("#open-staff")).to_be_visible()
    expect(page.locator("#previous")).to_be_visible()
    assert page.url.endswith(ids["manual_key"])

    page.locator("#previous").click()
    expect(page.locator("#open-staff")).to_be_visible()
    assert page.url.endswith(ids["demo"])
    expect(key).to_have_value("auto")
    page.locator('input[value="abc"]').check()
    page.locator("#run").click()
    expect(page.locator("#abc-read")).to_be_visible()
    ids["restored_keys"] = page.url.split("#job=")[1]
    original = ET.parse(score(ids["demo"])).getroot()
    assert [n.text for n in original.findall(".//key/fifths")] == ["2", "1"]
    assert xml_value(ET.parse(score(ids["restored_keys"])).getroot()) == xml_value(
        original
    )
    page.locator("#previous").click()
    expect(page.locator("#open-staff")).to_be_visible()
    assert page.url.endswith(ids["demo"])


def run(origin, chrome, artifacts=None):
    artifacts = artifacts or DATA / "验收"
    artifacts.mkdir(parents=True, exist_ok=True)
    errors, ids = [], {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=chrome,
            args=["--no-proxy-server", "--disable-dev-shm-usage"],
        )
        page = browser.new_page(
            viewport={"width": 1320, "height": 920}, accept_downloads=True
        )
        # Playwright 的断言单独计时。共用离线队列时，PDF 识谱可能占用超过 5 秒。
        page.set_default_timeout(TIMEOUT_MS)
        expect.set_options(timeout=TIMEOUT_MS)
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(origin)
        expect(page.locator("#run")).to_be_disabled()
        raw = EXAMPLES / "D-G.123"
        original_hash = sha256(raw.read_bytes()).hexdigest()
        page.locator("#source-file").set_input_files(raw)
        page.locator("#run").click()
        expect(page.locator("#open-staff")).to_be_visible()
        ids["input"] = page.url.split("#job=")[1]
        assert (
            raw.read_bytes() == (JOBS / ids["input"] / "输入/source.123").read_bytes()
        )
        page.locator("#open-staff").click()
        sheet = page.frame_locator("#edit-sheet")
        sheet.locator("#scnote-0").click()
        expect(page.locator("#selected-note")).to_contain_text("D4")
        expect(page.locator("#selected-note")).to_contain_text("简谱 1")
        page.locator("#edit-op").select_option("step-up")
        page.locator("#save-edit").click()
        expect(page.locator("#selected-note")).to_contain_text("E4")
        expect(page.locator("#save-edit")).to_be_enabled()
        ids["staff_edit"] = page.url.split("#job=")[1]
        assert_pitch_only(ids["input"], ids["staff_edit"], [0], "E")
        page.locator("#edit-numbered").click()
        page.locator("#edit-bar").select_option("2")
        expect(page.locator("#number-caption")).to_contain_text("1=G")
        page.locator(".digit-note").first.click()
        expect(page.locator("#selected-note")).to_contain_text("G4")
        page.locator("#edit-op").select_option("octave-down")
        page.locator("#save-edit").click()
        expect(page.locator("#selected-note")).to_contain_text("G3")
        expect(page.locator(".digit-note").first.locator(".dots").last).to_have_text(
            "•"
        )
        ids["number_edit"] = page.url.split("#job=")[1]
        assert_pitch_only(ids["staff_edit"], ids["number_edit"], [8], octave_delta=-1)
        page.locator("#edit-panel").screenshot(path=artifacts / "编辑-首调简谱.png")
        page.locator("#edit-op").select_option("degree-3")
        page.locator("#save-edit").click()
        expect(page.locator("#selected-note")).to_contain_text("B3")
        ids["degree"] = page.url.split("#job=")[1]
        assert_pitch_only(ids["number_edit"], ids["degree"], [8], "B")
        page.locator("#edit-op").select_option("eighth")
        page.locator("#save-edit").click()
        expect(page.locator(".digit-note").nth(1).locator("b")).to_have_text("0")
        ids["rhythm"] = page.url.split("#job=")[1]
        assert (
            performance(score(ids["rhythm"]))[1] == performance(score(ids["degree"]))[1]
        )
        page.locator(".digit-note").nth(1).click()
        page.locator("#edit-op").select_option("sound")
        page.locator("#save-edit").click()
        expect(page.locator(".digit-note").nth(1).locator("b")).to_have_text("1")
        ids["rest_to_note"] = page.url.split("#job=")[1]
        page.locator("#edit-op").select_option("rest")
        page.locator("#save-edit").click()
        expect(page.locator(".digit-note").nth(1).locator("b")).to_have_text("0")
        ids["note_to_rest"] = page.url.split("#job=")[1]
        page.locator('input[value="abc"]').check()
        page.locator("#run").click()
        expect(page.locator("#abc-read")).to_be_visible()
        ids["abc"] = page.url.split("#job=")[1]
        page.locator("#abc-read summary").click()
        expect(page.locator("#abc-body")).to_contain_text("K:D")
        assert not page.locator("#abc-body").evaluate("node => node.isContentEditable")
        with page.expect_download() as pending:
            page.locator("#downloads a").first.click()
        with TemporaryDirectory(dir=artifacts) as temp:
            abc = Path(temp) / "download.abc"
            pending.value.save_as(abc)
            recovered = Path(temp) / "recovered.musicxml"
            convert(abc, recovered)
            assert xml_value(ET.parse(recovered).getroot()) == xml_value(
                ET.parse(score(ids["note_to_rest"])).getroot()
            )
        page.locator("#previous").click()
        expect(page.locator("#open-numbered")).to_be_visible()
        assert page.url.endswith(ids["note_to_rest"])
        assert sha256(raw.read_bytes()).hexdigest() == original_hash
        page.goto(origin)
        # 这次走 demo 字段，验证移走本地金标后仍可编辑第三小节的 G。
        page.locator("#use-demo").click()
        expect(page.locator("#source-name")).to_have_text("D-G.123")
        page.locator('input[value="123"]').check()
        page.locator("#run").click()
        expect(page.locator("#open-staff")).to_be_visible()
        ids["demo"] = page.url.split("#job=")[1]
        check_key_history(page, ids)
        page.locator("#open-staff").click()
        data = json.loads((JOBS / ids["demo"] / "输出/editor/index.json").read_text())
        index = next(
            i
            for i, n in enumerate(data["notes"])
            if n["p"] == 0 and n["b"] == 2 and n["beats"] == "1"
        )
        node = "scnote-" + str(index)
        refs = json.loads((JOBS / ids["demo"] / "运行/editor-map.json").read_text())[
            node
        ]
        assert refs == [8]
        page.locator("#edit-bar").select_option("2")
        sheet.locator("#" + node).click()
        expect(page.locator("#selected-note")).to_contain_text("G4")
        page.locator("#edit-panel").screenshot(path=artifacts / "编辑-五线谱.png")
        page.locator("#edit-op").select_option("octave-up")
        page.locator("#save-edit").click()
        expect(page.locator("#selected-note")).to_contain_text("G5")
        ids["demo_edit"] = page.url.split("#job=")[1]
        assert_pitch_only(ids["demo"], ids["demo_edit"], refs, octave_delta=1)
        expect(page.locator("#previous")).to_be_visible()
        page.set_viewport_size({"width": 375, "height": 812})
        page.emulate_media(reduced_motion="reduce", color_scheme="dark")
        page.locator("#edit-numbered").click()
        expect(page.locator("#number-notes")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth") == 375
        page.locator("#edit-panel").screenshot(path=artifacts / "编辑-手机.png")
        page.set_viewport_size({"width": 812, "height": 375})
        assert page.evaluate("document.documentElement.scrollWidth") == 812
        page.reload()
        expect(page.locator("#open-staff")).to_be_visible()
        assert page.url.endswith(ids["demo_edit"])
        assert not errors, errors
        browser.close()
    (artifacts / "浏览器编辑验收.json").write_text(
        json.dumps(ids, ensure_ascii=False, indent=2)
    )
    print("桌面、手机、上传、双谱面编辑、时值、转调回退、失败恢复和 ABC 下载回读通过。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("origin")
    parser.add_argument("--chrome", required=True)
    parser.add_argument("--artifacts", type=Path)
    args = parser.parse_args()
    os.environ.setdefault("TMPDIR", str(DATA / "运行/tmp"))
    run(args.origin.rstrip("/"), args.chrome, args.artifacts)
