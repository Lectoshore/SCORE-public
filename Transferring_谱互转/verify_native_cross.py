"""只用原生文件测量 ABC 与 Dolce 简谱的直接互转。_Measure direct ABC and Dolce numbered-score conversions using native files alone."""

from concurrent.futures import ProcessPoolExecutor
import json

from audit import compare, read_score
from native_trial import ROOT, abc_tool, dolce


def run(source_dir):
    family, piece = source_dir.parts[-2:]
    current = ROOT / "validated" / family / piece
    output = ROOT / "native-cross" / family / piece
    output.mkdir(parents=True, exist_ok=True)
    log = output / "conversion.log"
    log.write_text("")
    source = read_score(ROOT / "masters" / family / piece / "score.musicxml")
    readings = {}
    for first, other in (("abc", "123"), ("123", "abc")):
        middle = output / ("to-" + other + "." + other)
        returned = output / ("returned." + first)
        end = output / ("returned-" + first + ".musicxml")
        dolce(current / ("score." + first), middle, log)
        dolce(middle, returned, log)
        if first == "abc":
            abc_tool("abc2xml", [returned], end, log)
        else:
            dolce(returned, end, log)
        readings[first] = compare(source, read_score(end), 1)
    print(f"{family}/{piece} native cross-conversion measured", flush=True)
    return family + "/" + piece, readings


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        result = dict(pool.map(run, sorted((ROOT / "sources").glob("*/*"))))
    (ROOT / "native-cross/metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n"
    )
