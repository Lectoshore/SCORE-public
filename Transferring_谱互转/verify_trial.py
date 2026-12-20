"""重新生成可编辑谱并用独立读取器核验。_Regenerate the editable scores and verify them with independent readers."""

from concurrent.futures import ThreadPoolExecutor
import json
import xml.etree.ElementTree as ET

from audit import compare, read_score, xml_value
from exchange import encode, decode
from masters import schema_check
from native_trial import ROOT, abc_tool, dolce


def verify(source_dir):
    family, piece = source_dir.parts[-2:]
    master = ROOT / "masters" / family / piece / "score.musicxml"
    out = ROOT / "validated" / family / piece
    encode(master, out)
    log = out / "external.log"
    log.write_text("")
    tree = ET.parse(master).getroot()
    original = xml_value(tree)
    counts = read_score(master)
    result = {}
    for fmt in ("abc", "123"):
        view = out / ("score." + fmt)
        restored = out / ("from_" + fmt + ".musicxml")
        decode(view, out / "notation.json", restored)
        schema_check(restored)
        actual = ET.parse(restored).getroot()
        identical = xml_value(actual) == original
        diffs = []
        for part_src, part_dst in zip(tree.findall("part"), actual.findall("part")):
            for m_src, m_dst in zip(
                part_src.findall("measure"), part_dst.findall("measure")
            ):
                if xml_value(m_src) != xml_value(m_dst):
                    for left, right in zip(list(m_src), list(m_dst)):
                        if xml_value(left) != xml_value(right):
                            diffs.append(
                                (
                                    part_src.get("id"),
                                    m_src.get("number"),
                                    xml_value(left),
                                    xml_value(right),
                                )
                            )
                            break
                if len(diffs) >= 2:
                    break
            if len(diffs) >= 2:
                break
        ext = out / ("external_" + fmt + ".musicxml")
        if fmt == "abc":
            abc_tool("abc2xml", [view], ext, log)
        else:
            dolce(view, ext, log)
        result[fmt] = {
            "xml_tree_equal": identical,
            "xml_diff_examples": diffs,
            "paired": compare(counts, read_score(restored), 1),
            "standalone": compare(counts, read_score(ext), 1),
        }
    print(
        f"{family}/{piece}",
        [
            (k, v["xml_tree_equal"], v["standalone"].get("pitch"))
            for k, v in result.items()
        ],
        flush=True,
    )
    (out / "metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n"
    )
    return family + "/" + piece, result


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = dict(pool.map(verify, sorted((ROOT / "sources").glob("*/*"))))
    summary = {
        k: {
            f: {
                "xml_tree_equal": v["xml_tree_equal"],
                **{
                    layer: {
                        m: [r["matched"], r["source"], r["returned"]]
                        for m, r in v[layer].items()
                    }
                    for layer in ("paired", "standalone")
                },
            }
            for f, v in d.items()
        }
        for k, d in results.items()
    }
    (ROOT / "validated/metrics.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1) + "\n"
    )
    failed = [
        f"{piece}/{fmt}"
        for piece, row in summary.items()
        for fmt, result in row.items()
        if not result["xml_tree_equal"]
    ]
    if failed:
        raise SystemExit("MusicXML tree differences in " + ", ".join(failed))
