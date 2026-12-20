"""直接用分数表示四分音符时值，独立精确比对 MusicXML。_Compare MusicXML in rational quarter-note units without MIDI."""

from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def xml_value(node):
    return (
        node.tag,
        tuple(sorted(node.attrib.items())),
        (node.text or "").strip(),
        tuple(xml_value(child) for child in node),
    )


def voices_in(part):
    result = defaultdict(set)
    for note in part.iter("note"):
        result[note.findtext("staff", "1")].add(note.findtext("voice", "1"))
    return {
        (staff, v): index
        for staff, names in result.items()
        for index, v in enumerate(
            sorted(
                names,
                key=lambda name: (
                    not name.isdigit(),
                    int(name) if name.isdigit() else name,
                ),
            ),
            1,
        )
    }


def read_score(path):
    root = ET.parse(path).getroot()
    if root.tag != "score-partwise" or not root.findall("part"):
        raise ValueError(f"No partwise score in {path}")
    counts = defaultdict(Counter)
    instruments = {
        node.get("id"): (node.findtext("midi-unpitched"), node.findtext("midi-program"))
        for node in root.findall(".//midi-instrument")
    }
    for index, part in enumerate(root.findall("part"), 1):
        names = voices_in(part)
        score_part = root.find(f"./part-list/score-part[@id='{part.get('id')}']")
        counts["part_names"][(index, score_part.findtext("part-name", ""))] += 1
        division = 1
        for bar, measure in enumerate(part.findall("measure"), 1):
            counts["measures"][(index, bar)] += 1
            cursor = previous = Fraction()
            for node in measure:
                origin = (index, bar, str(cursor))
                if node.tag == "attributes":
                    division = int(node.findtext("divisions", str(division)))
                    for child in node:
                        if child.tag != "divisions":
                            counts[child.tag][origin + (xml_value(child),)] += 1
                elif node.tag in {"backup", "forward"}:
                    step = Fraction(int(node.findtext("duration")), division)
                    cursor += step if node.tag == "forward" else -step
                elif node.tag == "direction":
                    onset = cursor + Fraction(
                        int(node.findtext("offset", "0")), division
                    )
                    for kind in node.findall("direction-type"):
                        counts["directions"][
                            (index, bar, str(onset), xml_value(kind))
                        ] += 1
                elif node.tag == "note":
                    is_chord = node.find("chord") is not None
                    duration = Fraction(int(node.findtext("duration", "0")), division)
                    beat = previous if is_chord else cursor
                    if not is_chord:
                        previous = beat
                        cursor += duration
                    pitch = node.find("pitch")
                    unpitched = node.find("unpitched")
                    if pitch is not None:
                        kind = "pitch"
                        spelling = (
                            pitch.findtext("step"),
                            str(Fraction(pitch.findtext("alter", "0"))),
                            pitch.findtext("octave"),
                        )
                    elif unpitched is not None:
                        kind = "unpitched"
                        spelling = (
                            unpitched.findtext("display-step"),
                            unpitched.findtext("display-octave"),
                        )
                    elif node.find("rest") is not None:
                        kind, spelling = "rest", ()
                    else:
                        raise ValueError(
                            f"Unknown note in {path} part {index} measure {bar}"
                        )
                    staff = node.findtext("staff", "1")
                    loc = (
                        index,
                        bar,
                        staff,
                        str(beat),
                        str(duration),
                        spelling,
                        node.find("grace") is not None,
                    )
                    voice = names[staff, node.findtext("voice", "1")]
                    counts[kind][loc + (voice,)] += 1
                    if kind == "unpitched":
                        inst = node.find("instrument")
                        identity = (
                            instruments.get(inst.get("id"), (None, None))[0]
                            if inst is not None
                            else None
                        )
                        counts["drum_instrument"][loc + (voice, identity)] += 1
                    if kind == "pitch":
                        counts["pitch_legacy"][loc] += 1
                    for mark in node:
                        if mark.tag in {
                            "pitch",
                            "unpitched",
                            "rest",
                            "voice",
                            "duration",
                            "staff",
                            "instrument",
                        }:
                            continue
                        counts[mark.tag][loc + (voice, xml_value(mark))] += 1
                else:
                    counts[node.tag][origin + (xml_value(node),)] += 1
    return counts


def compare(first, second, examples=0):
    report = {}
    for key in sorted(first.keys() | second.keys()):
        a, b = first.get(key, Counter()), second.get(key, Counter())
        report[key] = row = {
            "source": a.total(),
            "returned": b.total(),
            "matched": (a & b).total(),
        }
        if examples and a != b:
            row["missing_examples"] = list((a - b).items())[:examples]
            row["extra_examples"] = list((b - a).items())[:examples]
    return report


def baseline_report(root):
    results = {}
    for out in sorted((root / "baseline").glob("*/*")):
        if not out.is_dir():
            continue
        family, piece = out.parts[-2:]
        original = (
            (root / "sources" / family / piece / "score.musicxml")
            if family == "MusicXML"
            else (out / "abc_import.musicxml")
        )
        src = read_score(original)
        results[f"{family}/{piece}"] = {}
        for route in ("abc", "123"):
            ref = read_score(out / f"via_{route}.musicxml")
            results[f"{family}/{piece}"][route] = compare(src, ref, 2)
    return results


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    data = baseline_report(root)
    (root / "baseline" / "metrics.json").write_text(
        json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    )
    for family in ("SCORES", "MusicXML"):
        for route in ("abc", "123"):
            print(family, route)
            for metric in (
                "pitch_legacy",
                "pitch",
                "rest",
                "tie",
                "time-modification",
                "clef",
                "time",
                "key",
            ):
                rows = [
                    tracks[route].get(metric, {})
                    for key, tracks in data.items()
                    if key.startswith(family + "/")
                ]
                total = {
                    f: sum(row.get(f, 0) for row in rows)
                    for f in ("source", "returned", "matched")
                }
                print(
                    metric,
                    total,
                    sum(
                        row.get("source", 0)
                        == row.get("matched", 0)
                        == row.get("returned", 0)
                        for row in rows
                    ),
                )
