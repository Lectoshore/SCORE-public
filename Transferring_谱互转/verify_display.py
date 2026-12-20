"""对照实音起止、音高和小节长度核验展示谱。_Check displayed notation against sounding onsets, releases, pitches and bar lengths."""

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import hashlib
import json
import xml.etree.ElementTree as ET

from display_score import ABC_FIELD, derive, pitch_number, simplify_releases
from exchange import get_pitch
from native_trial import ROOT, dolce


def performance(path):
    events = Counter()
    bars = {}
    doc = ET.parse(path)
    for part in doc.findall("part"):
        ident = part.get("id")
        divisions = 1
        shift = 0
        origin = Fraction()
        by_voice = defaultdict(list)
        for bar in part.findall("measure"):
            cursor = last = maximum = Fraction()
            for node in bar:
                if node.tag == "attributes":
                    divisions = int(node.findtext("divisions", str(divisions)))
                    t = node.find("transpose")
                    if t is not None:
                        shift = int(t.findtext("chromatic", "0")) + 12 * int(
                            t.findtext("octave-change", "0")
                        )
                elif node.tag in {"backup", "forward"}:
                    d = Fraction(int(node.findtext("duration")), divisions)
                    cursor += d if node.tag == "forward" else -d
                elif node.tag == "note":
                    d = Fraction(int(node.findtext("duration", "0")), divisions)
                    if node.find("chord") is None:
                        last = cursor
                        cursor += d
                    p = get_pitch(node)
                    if p is not None:
                        if p[1] is None:
                            inst = node.find("instrument")
                            sound = (
                                "drum",
                                p[0],
                                p[2],
                                inst.get("id") if inst is not None else "",
                            )
                        else:
                            sound = ("pitch", pitch_number(p) + shift)
                        key = (
                            ident,
                            node.findtext("staff", "1"),
                            node.findtext("voice", "1"),
                            sound,
                        )
                        on = origin + last
                        by_voice[key].append(
                            (
                                on,
                                d,
                                Fraction(node.get("attack", "0")) / divisions,
                                Fraction(node.get("release", "0")) / divisions,
                                node.find("tie[@type='stop']") is not None,
                                node.find("tie[@type='start']") is not None,
                            )
                        )
                maximum = max(maximum, cursor)
            bars[ident, bar.get("number")] = maximum
            origin += maximum
        for key, seq in by_voice.items():
            active = defaultdict(list)
            for on, d, attack, release, stop, start in sorted(seq, key=lambda e: e[0]):
                actual_start = active[on].pop(0) if stop and active[on] else on + attack
                if start:
                    active[on + d].append(actual_start)
                else:
                    events[key + (actual_start, on + d + release)] += 1
            for end, starts in active.items():
                for on in starts:
                    events[key + (on, end)] += 1
    return events, bars


def numbered_events(tree):
    out = Counter()
    for pi, part in enumerate(tree.findall("part"), 1):
        divisions = 1
        transposition = 0
        for mi, bar in enumerate(part.findall("measure"), 1):
            beat = on = Fraction()
            for node in bar:
                if node.tag == "attributes":
                    divisions = int(node.findtext("divisions", str(divisions)))
                    t = node.find("transpose")
                    if t is not None:
                        transposition = int(t.findtext("chromatic", "0")) + 12 * int(
                            t.findtext("octave-change", "0")
                        )
                elif node.tag in {"backup", "forward"}:
                    duration = Fraction(int(node.findtext("duration")), divisions)
                    beat += duration if node.tag == "forward" else -duration
                elif node.tag == "note":
                    d = Fraction(int(node.findtext("duration", "0")), divisions)
                    if node.find("chord") is None:
                        on = beat
                        beat += d
                    if node.find("pitch") is not None:
                        out[
                            pi, mi, on, d, pitch_number(get_pitch(node)) + transposition
                        ] += 1
    return out


def sounding_tracks(events):
    """键盘分谱表和鼓音符的显示位置均不改变事件记录。_Splitting keyboard staves or repositioning drum notes leaves recorded events intact."""
    result = Counter()
    for (part, staff, voice, pitch, start, end), count in events.items():
        sound = ("drum", pitch[-1]) if pitch[0] == "drum" and pitch[-1] else pitch
        result[part, sound, start, end] += count
    return result


def verify(path):
    family, piece = path.parts[-3:-1]
    dest = ROOT / "display" / family / piece
    out = dest / "staff.musicxml"
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    view = dest / "numbered.123"
    info = derive(path, out, view)
    native = dest / "numbered-readback.musicxml"
    (dest / "numbered-reader.log").write_text("")
    dolce(view, native, dest / "numbered-reader.log")
    reference = ET.parse(path)
    if reference.find(f".//miscellaneous-field[@name='{ABC_FIELD}']") is not None:
        for part in reference.findall("part"):
            simplify_releases(part)
    expected, actual = numbered_events(reference), numbered_events(ET.parse(native))
    assert expected == actual, (
        piece,
        "concert numbered pitches",
        list((expected - actual).items())[:3],
    )
    a, b = performance(path), performance(out)
    if info["source_is_canonical_abc"]:
        a, b = (sounding_tracks(a[0]), a[1]), (sounding_tracks(b[0]), b[1])
    if a != b:
        raise ValueError(
            f"{family}/{piece} sounding differences {list((a[0] - b[0]).items())[:3]}"
        )
    assert (
        before == hashlib.sha256(path.read_bytes()).hexdigest() == info["source_sha256"]
    )
    report = {
        "source_sha256": before,
        "concert_attacks_and_releases_exact": True,
        "bar_spans_exact": True,
        "sounding_events": a[0].total(),
        "part_measures": len(a[1]),
        "numbered_concert_events_exact": expected.total(),
        "staff_short_rests_before": sum(p["short_rests_before"] for p in info["parts"]),
        "staff_short_rests_after": sum(p["short_rests_after"] for p in info["parts"]),
        "merged_compound_pulses": sum(
            len(p.get("merged_pulses", [])) for p in info["parts"]
        ),
        "rebeamed_notes": sum(p.get("rebeamed_notes", 0) for p in info["parts"]),
        "octave_transposed_parts": [
            p["name"] for p in info["parts"] if p.get("octave_written_up")
        ],
        "range_review": [
            [p["name"], p["range_review"]] for p in info["parts"] if "range_review" in p
        ],
    }
    (dest / "changes.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=1) + "\n"
    )
    if family == "SCORES":
        assert report["staff_short_rests_after"] == 0, (piece, "visible short rest")
    if piece == "首04":
        assert len(info["parts"][2]["merged_pulses"]) == 42
        for part, step in zip(
            ET.parse(out).findall("part")[:2], ("G", "A"), strict=True
        ):
            notes = part.find("measure[@number='18']").findall("note")
            assert [n.findtext("type") for n in notes] == ["eighth"] * 3 + [
                "quarter",
                "eighth",
            ]
            assert (
                notes[3].findtext("pitch/step") == step
                and notes[3].get("release") == "-15"
            )
    print(f"{family}/{piece} display passed", flush=True)
    return family + "/" + piece, report


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = dict(
            pool.map(verify, sorted((ROOT / "masters").glob("*/*/score.musicxml")))
        )
    (ROOT / "display/metrics.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1) + "\n"
    )
