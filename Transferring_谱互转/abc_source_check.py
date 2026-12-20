"""独立解析金标中明确约定的 abcmidi 语法子集。_Parse the abcmidi subset used in the reference scores independently."""

from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from audit import compare

PITCH = re.compile(r"([\^_=]*)([A-Ga-g])([,']*)(-?)")
LENGTH = re.compile(r"(\d*)(?:(/)(\d*))?")
CHUNK = re.compile(r"\[V:(\d+)\]([^|]*)\|")
NATURAL = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def abc_events(source, *, details=None, issues=None):
    result = defaultdict(Counter)
    bars = Counter()
    drums = set()
    pending = defaultdict(dict)
    for line in source.read_text().splitlines():
        if line.startswith("V:") and "perc" in line.split():
            drums.add(int(line.split()[0][2:]))
        if line.startswith("L:"):
            unit = 4 * Fraction(line[2:])
        if not line.startswith("[V:"):
            continue
        chunks = list(CHUNK.finditer(line))
        if "".join(m[0] for m in chunks) != line:
            raise ValueError(f"Unrecognised measure syntax in {source}")
        for chunk in chunks:
            voice = int(chunk[1])
            bars[voice] += 1
            bar = bars[voice]
            result["measure"][voice, bar] += 1
            acc = {}
            beat = Fraction(0)
            music = chunk[2].strip()
            while music:
                music = music.lstrip()
                chord = music.startswith("[")
                if chord:
                    end = music.index("]")
                    atom, music = music[1:end], music[end + 1 :]
                else:
                    atom = music
                notes = []
                previous = pending[voice]
                following = {}
                used_ties = set()
                if atom.startswith("z"):
                    atom = atom[1:]
                    notes.append(("rest", (), False, False, None))
                else:
                    while atom:
                        n = PITCH.match(atom)
                        if n is None:
                            raise ValueError(f"{source} unknown ABC {atom[:20]}")
                        mark, step, octs, tie = n.groups()
                        octave = (
                            4 + int(step.islower()) + octs.count("'") - octs.count(",")
                        )
                        step = step.upper()
                        k = step
                        if mark:
                            acc[k] = mark.count("^") - mark.count("_")
                        ident = (step, octave)
                        alter = acc.get(k, previous.get(ident, 0))
                        stop = (
                            ident in previous
                            and previous[ident] == alter
                            and ident not in used_ties
                        )
                        if stop:
                            used_ties.add(ident)
                        if voice in drums:
                            value = (
                                "drum",
                                (
                                    step,
                                    octave,
                                    12 * (octave + 1) + NATURAL[step] + alter,
                                ),
                            )
                        else:
                            value = ("pitch", (step, alter, octave))
                        notes.append((*value, bool(tie), stop, (step, octave, alter)))
                        atom = atom[n.end() :]
                        if not chord:
                            break
                if not chord:
                    music = atom
                length = LENGTH.match(music)
                top, slash, bottom = length.groups()
                duration = unit * Fraction(
                    int(top or 1), int(bottom or (2 if slash else 1))
                )
                music = music[length.end() :]
                tie_all = music.startswith("-")
                if tie_all:
                    music = music[1:]
                if issues is not None:
                    for ident in previous.keys() - used_ties:
                        issues.append(
                            [voice, bar, str(beat), *ident, "no matching next head"]
                        )
                for kind, pitch, tie, stop, spelling in notes:
                    key = (voice, bar, str(beat), str(duration), pitch)
                    result[kind][key] += 1
                    if tie or tie_all:
                        result["tie_starts"][key] += 1
                        following[spelling[:2]] = spelling[2]
                    if details is not None:
                        details[voice, bar].append(
                            (kind, pitch, beat, duration, tie or tie_all, stop)
                        )
                pending[voice] = following
                beat += duration
    return result


def xml_events(path):
    result = defaultdict(Counter)
    root = ET.parse(path)
    ids = {
        n.get("id"): int(n.findtext("midi-unpitched")) - 1
        for n in root.findall(".//midi-instrument")
        if n.find("midi-unpitched") is not None
    }
    for voice, part in enumerate(root.findall("part"), 1):
        div = 1
        for bar, m in enumerate(part.findall("measure"), 1):
            result["measure"][voice, bar] += 1
            beat = start = Fraction(0)
            for node in m:
                if node.tag == "attributes":
                    div = int(node.findtext("divisions", str(div)))
                if node.tag in ("backup", "forward"):
                    beat += Fraction(int(node.findtext("duration")), div) * (
                        1 if node.tag == "forward" else -1
                    )
                if node.tag != "note":
                    continue
                duration = Fraction(int(node.findtext("duration", "0")), div)
                if node.find("chord") is None:
                    start = beat
                    beat += duration
                if node.find("pitch") is not None:
                    p = (
                        node.findtext("pitch/step"),
                        int(node.findtext("pitch/alter", "0")),
                        int(node.findtext("pitch/octave")),
                    )
                    kind = "pitch"
                elif node.find("unpitched") is not None:
                    inst = node.find("instrument")
                    p = (
                        node.findtext("unpitched/display-step"),
                        int(node.findtext("unpitched/display-octave")),
                        ids.get(inst.get("id")) if inst is not None else None,
                    )
                    kind = "drum"
                else:
                    kind, p = "rest", ()
                key = (voice, bar, str(start), str(duration), p)
                result[kind][key] += 1
                if node.find("tie[@type='start']") is not None:
                    result["tie_starts"][key] += 1
    return result


if __name__ == "__main__":
    import json

    root = Path(__file__).resolve().parent
    results = {}
    for p in sorted((root / "sources/SCORES").glob("*/score.abc")):
        xml = root / "baseline/SCORES" / p.parent.name / "abc_import.musicxml"
        dst = xml_events(xml)
        rows = compare(abc_events(p), dst, 3)
        results[p.parent.name] = rows
        print(
            p.parent.name,
            [(k, r["source"], r["matched"], r["returned"]) for k, r in rows.items()],
        )
    (root / "baseline/abc_ingress.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1) + "\n"
    )
