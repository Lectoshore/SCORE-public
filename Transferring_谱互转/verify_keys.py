"""独立核对 D 调、G 调、转调和关系小调的首调唱名。_Check movable do in D, G, key changes and relative minor keys independently."""

import json
import xml.etree.ElementTree as ET

from audit import xml_value
from convert_score import convert
from display_score import derive
from masters import schema_check
from native_trial import ROOT, abc_tool, dolce

# 直接写出各音级的绝对记谱音高，不调用编码器。_Specify the written pitch of each degree independently of the encoder.
# 八度沿用以 C4 表示中央 C 的科学音高记号。_Use scientific pitch notation with C4 for middle C.
SCALES = {"D": ["D4", "F#4", "G4", "C#5"], "G": ["G4", "B4", "C5", "F#5"]}
SECOND = {"D": ["D3", "D5", "F4", "F#4"], "G": ["G3", "G5", "Bb4", "B4"]}
LAST = {"D": ["G#4", "G4", "C#4", "D5"], "G": ["C#5", "C5", "F#4", "G5"]}
FIFTHS = {"D": "2", "G": "1", "Bm": "2", "Em": "1"}


def read(path):
    root = ET.parse(path).getroot()
    keys = []
    pitches = []
    for bar in root.findall("part/measure"):
        key = bar.find("attributes/key")
        if key is not None:
            keys.append(
                (
                    bar.get("number"),
                    key.findtext("fifths"),
                    key.findtext("mode", "major"),
                )
            )
        notes = []
        for n in bar.findall("note"):
            p = n.find("pitch")
            alt = int(p.findtext("alter", "0"))
            notes.append(
                p.findtext("step")
                + "#" * max(0, alt)
                + "b" * max(0, -alt)
                + p.findtext("octave")
            )
        pitches.append(notes)
    return keys, pitches


def run(first, second, minor=False):
    piece = f"key-{first}-to-{second}"
    d = ROOT / "supplementary" / piece
    d.mkdir(exist_ok=True)
    raw = d / "source.123"
    left = first if minor else "1=" + first
    right = second if minor else "1=" + second
    raw.write_text(
        f'%123-1.0\nT:Key {first} to {second}\nM:4/4\nK:{left}\nV:1 clef=treble name="Melody"\n'
        f"1 3 4 7 |\n1, 1' b3 n3 |\n[K:{right}] 1 3 4 7 |\n#4 n4 7, 1' |]\n"
    )
    relative = {"Bm": "D", "Em": "G"}
    tonic, change = relative.get(first, first), relative.get(second, second)
    expected = [SCALES[tonic], SECOND[tonic], SCALES[change], LAST[change]]
    mode = "minor" if minor else "major"
    expected_keys = [("1", FIFTHS[first], mode), ("3", FIFTHS[second], mode)]
    (d / "reader.log").write_text("")
    imported = d / "reader.musicxml"
    dolce(raw, imported, d / "reader.log")
    assert read(imported) == (expected_keys, expected), (piece, "input", read(imported))
    tree = ET.parse(imported)
    tree.getroot().set("version", "4.0")
    master = d / "master.musicxml"
    tree.write(master, encoding="utf-8", xml_declaration=True)
    schema_check(master)
    from_raw = d / "verified-native.musicxml"
    convert(raw, from_raw)
    assert read(from_raw) == (expected_keys, expected)
    if minor:
        alternative = d / "six-tonic.123"
        alternative.write_text(
            raw.read_text()
            .replace("K:" + first, "K:6=" + first[:-1])
            .replace("K:" + second, "K:6=" + second[:-1])
        )
        convert(alternative, from_raw)
        assert read(from_raw) == (expected_keys, expected)
    view = d / "display.123"
    derive(master, d / "display.musicxml", view)
    dolce(view, d / "display-readback.musicxml", d / "reader.log")
    assert read(d / "display-readback.musicxml") == (expected_keys, expected)
    for fmt, other in (("123", "abc"), ("abc", "123")):
        output = d / ("score." + fmt)
        convert(master, output)
        encoded = output.read_text()
        header = left if fmt == "123" else first
        inline = right if fmt == "123" else second
        assert (
            "K:" + header
        ) in encoded.splitlines() and "[K:" + inline + "]" in encoded
        native = d / ("native-" + fmt + ".musicxml")
        if fmt == "abc":
            abc_tool("abc2xml", [output], native, d / "reader.log")
        else:
            dolce(output, native, d / "reader.log")
        assert read(native) == (expected_keys, expected), (piece, fmt, read(native))
        cross = d / ("via-" + fmt + "." + other)
        convert(output, cross)
        end = d / ("via-" + fmt + ".musicxml")
        convert(cross, end)
        assert xml_value(ET.parse(end).getroot()) == xml_value(tree.getroot())
    return piece, {
        "native_input_keys": expected_keys,
        "expected_absolute_pitches": expected,
        "four_measures_16_notes": True,
        "both_native_readers_match": True,
        "both_portable_cycles_exact": True,
    }


if __name__ == "__main__":
    results = dict(
        run(a, b, minor)
        for a, b, minor in (
            ("D", "G", False),
            ("G", "D", False),
            ("Bm", "Em", True),
            ("Em", "Bm", True),
        )
    )
    d = ROOT / "supplementary/clarinet"
    derive(d / "written.musicxml", d / "staff.musicxml", d / "concert.123")
    dolce(d / "concert.123", d / "concert.musicxml", d / "reader.log")
    assert read(d / "written.musicxml")[0] == [("1", "4", "major"), ("3", "3", "major")]
    expected = read(ROOT / "supplementary/key-D-to-G/master.musicxml")
    assert read(d / "concert.musicxml") == expected
    results["Bb_clarinet"] = {
        "written_keys": ["E", "A"],
        "sounding_numbered_keys": ["1=D", "1=G"],
        "concert_notes_exact": 16,
    }
    (ROOT / "supplementary/key_metrics.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    )
    print(list(results))
