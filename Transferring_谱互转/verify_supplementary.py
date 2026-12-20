"""用两组单独计数的小样检查原生输入和记谱标记。_Test native input and notation marks on two separately counted fixtures."""

from fractions import Fraction
import json
import re
import xml.etree.ElementTree as ET
from tempfile import TemporaryDirectory
from pathlib import Path

from audit import xml_value
from convert_score import convert
from exchange import decode, encode
from masters import schema_check
from native_trial import ROOT, dolce

EXTRA = ROOT / "supplementary"
# 按 native-123/source.123 的两小节手写预期值。_Derive expectations by hand from the two bars in native-123/source.123.
NATIVE_NOTES = [
    (1, "0", "1", "G", 0, 4, False, ()),
    (1, "1", "1/2", "A", 0, 4, False, ()),
    (1, "3/2", "1/2", "B", 0, 4, False, ()),
    (1, "2", "2", "D", 0, 5, False, ()),
    (1, "2", "2", "G", 0, 5, True, ()),
    (2, "0", "1", "rest", 0, None, False, ()),
    (2, "1", "1", "C", 1, 5, False, ()),
    (2, "2", "1", "D", 0, 5, False, ("start",)),
    (2, "3", "1", "D", 0, 5, False, ("stop",)),
]


def note_list(score):
    output = []
    div = 1
    for m, bar in enumerate(score.findall("part/measure"), 1):
        div = int(bar.findtext("attributes/divisions", str(div)))
        t = onset = Fraction()
        for n in bar.findall("note"):
            d = Fraction(int(n.findtext("duration")), div)
            chord = n.find("chord") is not None
            if not chord:
                onset = t
                t += d
            octv = n.findtext("pitch/octave")
            output.append(
                (
                    m,
                    str(onset),
                    str(d),
                    n.findtext("pitch/step", "rest"),
                    int(n.findtext("pitch/alter", "0")),
                    int(octv) if octv else None,
                    chord,
                    tuple(e.get("type") for e in n.findall("tie")),
                )
            )
    return output


def negative_checks(master, work):
    encode(master, work)
    lines = (work / "score.abc").read_text().splitlines()
    checks = {}
    for name, bar, position in (
        ("changed_measure_length", "1.1", 0),
        ("changed_tied_pitch", "1.2", 2),
    ):
        changed = list(lines)
        i = next(i for i, line in enumerate(changed) if line.endswith("% @bar " + bar))
        words = changed[i].split()
        if name == "changed_measure_length":
            words[position] += "2"
        else:
            words[position] = re.sub(r"([a-g])", r"\1'", words[position], count=1)
        changed[i] = " ".join(words)
        candidate = work / (name + ".abc")
        candidate.write_text("\n".join(changed) + "\n")
        try:
            decode(candidate, work / "notation.json", work / "unaccepted.musicxml")
        except ValueError as exc:
            assert (
                "measure length" if name == "changed_measure_length" else "tie"
            ) in str(exc)
            assert not (work / "unaccepted.musicxml").exists()
            checks[name] = str(exc)
        else:
            raise AssertionError(name)
    return checks


def check():
    output = {}
    d = EXTRA / "native-123"
    reader = d / "reader.musicxml"
    (d / "external.log").write_text("")
    dolce(d / "source.123", reader, d / "external.log")
    tree = ET.parse(reader)
    assert note_list(tree) == NATIVE_NOTES
    assert (
        tree.findtext(".//key/fifths") == "1" and tree.findtext(".//time/beats") == "4"
    )
    tree.getroot().set("version", "4.0")
    master = d / "source.musicxml"
    tree.write(master, encoding="utf-8", xml_declaration=True)
    schema_check(master)
    result = {"hand_checked_input_events": len(NATIVE_NOTES)}
    with TemporaryDirectory(dir=d) as tmp:
        result["rejected_edits"] = negative_checks(master, Path(tmp))
    output["native-123"] = result
    for name in ("native-123", "minor-markings"):
        d = EXTRA / name
        src = d / "source.musicxml"
        source = ET.parse(src)
        schema_check(src)
        checks = output.setdefault(name, {})
        for first, other in (("abc", "123"), ("123", "abc")):
            edition = d / ("portable." + first)
            crossed = d / ("via-" + first + "." + other)
            end = d / ("via-" + first + ".musicxml")
            convert(src, edition)
            convert(edition, crossed)
            convert(crossed, end)
            assert xml_value(ET.parse(end).getroot()) == xml_value(source.getroot())
            checks[first + "_cross_tree_equal"] = True
        if name == "minor-markings":
            marks = {
                tag: len(source.findall(".//" + tag))
                for tag in (
                    "lyric",
                    "repeat",
                    "print",
                    "transpose",
                    "harmony",
                    "dynamics",
                    "slur",
                    "tuplet",
                    "grace",
                )
            }
            assert all(marks.values()) and source.findtext(".//key/mode") == "minor"
            assert source.find(".//print[@new-page='yes']") is not None
            checks["source_marks"] = marks
        else:
            assert note_list(ET.parse(d / "via-123.musicxml")) == NATIVE_NOTES
    (EXTRA / "metrics.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n"
    )
    print(output)


if __name__ == "__main__":
    check()
