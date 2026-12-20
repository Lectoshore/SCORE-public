"""两套曲集均用未经修改的转换器跑基线。_Run the unmodified converters on both collections to establish a baseline."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
IMAGE = "sha256:9c7f200c07e3d4a03e7249d2c16bf66a51120fb876aa2242cf31451412543289"


def abc_tool(tool, args, output, log):
    command = [
        sys.executable,
        "-B",
        str(ROOT / "tools/abc" / (tool + ".py")),
        *map(str, args),
    ]
    with output.open("wb") as out, log.open("ab") as err:
        subprocess.run(command, stdout=out, stderr=err, check=True, timeout=240)
    if not output.stat().st_size:
        raise ValueError(f"Empty file from {tool}: {output}")


def dolce_command(source, output, options):
    tool = ROOT / "tools/dolce"
    runtime = os.environ.get("SCORES_DOLCE_RUNTIME")
    if runtime:
        return [str(Path(runtime) / "ld-linux-x86-64.so.2"), "--library-path", runtime,
                str(tool / "dolce"), "convert", str(source.resolve()), *options, "-o", str(output.resolve())]
    return [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "-v",
        f"{tool}:/tool:ro",
        "-v",
        f"{source.resolve()}:/input{source.suffix}:ro",
        "-v",
        f"{output.parent.resolve()}:/out",
        "-v",
        "/usr/share/fonts/truetype:/usr/share/fonts/truetype:ro",
        IMAGE,
        "/tool/dolce",
        "convert",
        f"/input{source.suffix}",
        *options,
        "-o",
        f"/out/{output.name}",
    ]


def dolce(source, output, log):
    command = dolce_command(source, output, ["--no-layout"])
    with log.open("ab") as records:
        subprocess.run(command, stdout=records, stderr=records, check=True, timeout=180)


def run(source_dir):
    family, piece = source_dir.parts[-2:]
    out = ROOT / "baseline" / family / piece
    out.mkdir(parents=True, exist_ok=True)
    log = out / "conversion.log"
    log.write_text("")
    if family == "MusicXML":
        score = source_dir / "score.musicxml"
    else:
        score = out / "abc_import.musicxml"
        abc_tool("abc2xml", [source_dir / "score.abc"], score, log)
    ET.parse(score)
    abc = out / "plain.abc"
    abc_tool("xml2abc", ["-d", "8", "-c", "6", "-x", score], abc, log)
    abc_tool("abc2xml", [abc], out / "via_abc.musicxml", log)
    numbered = out / "plain.123"
    dolce(score, numbered, log)
    dolce(numbered, out / "via_123.musicxml", log)
    print(f"{family}/{piece}", flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run, sorted((ROOT / "sources").glob("*/*"))))
