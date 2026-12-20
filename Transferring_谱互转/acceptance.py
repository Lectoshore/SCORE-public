"""校验发布谱、源文件和独立读取的 MusicXML 元素顺序。_Check releases, sources and the independently read MusicXML sequence."""

import csv
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from convert_score import convert
from masters import schema_check
from native_trial import ROOT


def data(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(path):
    root = ET.parse(path).getroot()
    for n in root.iter():
        # 仅忽略元素间的缩进，保留文本内空白。_Ignore indentation between elements and preserve whitespace in text.
        if len(n) and n.text is not None and not n.text.strip():
            n.text = None
        if n.tail is not None and not n.tail.strip():
            n.tail = None
    return hashlib.sha256(
        ET.canonicalize(ET.tostring(root, encoding="unicode")).encode()
    ).hexdigest()


def verify_one(master):
    family, piece = master.parts[-3:-1]
    key = family + "/" + piece
    dest = ROOT / "validated" / family / piece
    digest = canonical(master)
    schema_check(master)
    for fmt in ("abc", "123"):
        f = dest / ("from_" + fmt + ".musicxml")
        assert canonical(f) == digest, (piece, fmt)
    with TemporaryDirectory(dir=dest) as tmp:
        w = Path(tmp)
        for source in (
            dest / "portable/score.abc",
            dest / "portable/score.123",
            dest / "numbered.musicxml",
        ):
            out = w / "checked.musicxml"
            convert(source, out)
            assert canonical(out) == digest, (piece, source)
        if family == "SCORES":
            convert(
                ROOT / "sources" / family / piece / "score.abc", w / "ingress.musicxml"
            )
            normalized = ET.parse(w / "ingress.musicxml")
            original = ET.parse(master)
            # 部分外部工具在导入时会写入当天的出版日期。_Some readers add today’s publication date on import.
            normalized.find(".//encoding-date").text = original.findtext(
                ".//encoding-date"
            )
            normalized.write(w / "ingress.musicxml", encoding="utf-8")
            assert canonical(w / "ingress.musicxml") == digest, (
                piece,
                "native ABC ingress",
            )
    return key, {
        "canonical_master_sha256": digest,
        "files": {
            str(f.relative_to(ROOT)): sha(f)
            for f in (
                master,
                dest / "numbered.musicxml",
                dest / "portable/score.abc",
                dest / "portable/score.123",
                ROOT / "display" / family / piece / "staff.musicxml",
                ROOT / "display" / family / piece / "numbered.123",
            )
        },
        "both_canonical_returns": True,
        "three_normal_cli_inputs_pass": True,
    }


def main():
    source = data("sources/manifest.json")
    for filename, record in source.items():
        assert sha(ROOT / filename) == record["sha256"]
        if filename.startswith("sources/"):
            assert sha(Path(record["origin"])) == record["sha256"]
    with ProcessPoolExecutor(max_workers=3) as pool:
        result = dict(
            pool.map(verify_one, sorted((ROOT / "masters").glob("*/*/score.musicxml")))
        )
    assert len(result) == 20
    edits = data("validated/edit_checks.json")
    metrics = data("validated/metrics.json")
    display = data("display/metrics.json")
    assert result.keys() == edits.keys() == metrics.keys() == display.keys()
    rows = []
    for k, v in result.items():
        assert (
            edits[k]["numbered_musicxml"]["octave_and_lyric_edit_exact"]
            and edits[k]["wrong_companion_rejected"]
        )
        assert (
            display[k]["concert_attacks_and_releases_exact"]
            and display[k]["bar_spans_exact"]
        )
        for fmt in ("abc", "123"):
            assert metrics[k][fmt]["xml_tree_equal"] and all(
                x is True for name, x in edits[k][fmt].items() if name != "edits"
            )
        rows.append(
            [
                k,
                metrics[k]["abc"]["paired"]["pitch"][1],
                metrics[k]["abc"]["paired"].get("unpitched", [0, 0, 0])[1],
                metrics[k]["abc"]["paired"].get("rest", [0, 0, 0])[1],
                "通过",
                "通过",
                "通过",
                "通过",
                display[k]["merged_compound_pulses"],
                display[k]["concert_attacks_and_releases_exact"],
                metrics[k]["abc"]["standalone"]["pitch"][0],
                metrics[k]["123"]["standalone"]["pitch"][0],
            ]
        )
    with (ROOT / "逐首成绩.tsv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow(
            [
                "组别/曲名",
                "有音高事件",
                "非定音打击事件",
                "休止",
                "ABC往返",
                "123往返",
                "简谱MusicXML往返",
                "改音和节奏后跨格式",
                "展示层合并大拍",
                "展示实音起收一致",
                "外部读取普通ABC音符匹配",
                "外部读取普通123音符匹配",
            ]
        )
        writer.writerows(rows)
    assert all(
        v["same_events"] for v in data("masters/abc_reading_crosscheck.json").values()
    )
    assert len(data("supplementary/key_metrics.json")) == 5
    (ROOT / "validated/acceptance.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        "20 scores passed final canonical and ordinary CLI checks; 30 original score hashes verified"
    )


if __name__ == "__main__":
    main()
