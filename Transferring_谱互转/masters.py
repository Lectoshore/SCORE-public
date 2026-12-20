"""不改动两套金标，生成并校验可编辑母谱。_Build and verify editable masters while keeping both reference sets intact."""

from collections import Counter, defaultdict
from fractions import Fraction
import json
import os
import subprocess
import xml.etree.ElementTree as ET

from abc_source_check import abc_events, xml_events
from audit import compare
from native_trial import ROOT


def schema_check(path):
    schema = ROOT / "tools/musicxml4"
    result = subprocess.run(
        [
            "xmllint",
            "--nonet",
            "--noout",
            "--schema",
            str(schema / "musicxml.xsd"),
            str(path),
        ],
        env={**os.environ, "XML_CATALOG_FILES": str(schema / "catalog.xml")},
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise ValueError(result.stderr[:2100])


def notation_ties(note, start, stop):
    for el in note.findall("tie"):
        note.remove(el)
    notations = note.find("notations")
    if notations is not None:
        for el in list(notations):
            if el.tag in {"slur", "tied"}:
                notations.remove(el)
    types = (["stop"] if stop else []) + (["start"] if start else [])
    pos = list(note).index(note.find("duration")) + 1
    for kind in types:
        note.insert(pos, ET.Element("tie", type=kind))
        pos += 1
        if notations is None:
            notations = ET.SubElement(note, "notations")
        ET.SubElement(notations, "tied", type=kind)
    if notations is not None and not len(notations):
        note.remove(notations)


def correct_abc(path, tree, records):
    rows = defaultdict(list)
    dangling = []
    original = abc_events(path, details=rows, issues=dangling)
    records["source_tie_issues"] = dangling
    changes = Counter()
    for pi, part in enumerate(tree.findall("part"), 1):
        partdef = tree.find(f"part-list/score-part[@id='{part.get('id')}']")
        labels = {
            int(e.findtext("midi-unpitched")) - 1: e.get("id")
            for e in partdef.findall("midi-instrument")
            if e.find("midi-unpitched") is not None
        }
        divisions = 1
        for mi, bar in enumerate(part.findall("measure"), 1):
            divisions = int(bar.findtext("attributes/divisions", str(divisions)))
            beat = onset = Fraction(0)
            state = {}
            for note, (kind, pitch, t, length, start, stop) in zip(
                bar.findall("note"), rows[pi, mi], strict=True
            ):
                d = Fraction(int(note.findtext("duration")), divisions)
                if note.find("chord") is None:
                    onset = beat
                    beat += d
                if (t, length) != (onset, d):
                    raise ValueError(f"ABC onset or duration conflict at {pi}.{mi}")
                if kind == "pitch":
                    step, alter, octave = pitch
                    p = note.find("pitch")
                    if (step, octave) != (
                        p.findtext("step"),
                        int(p.findtext("octave")),
                    ):
                        raise ValueError(f"Wrong ABC note alignment at {pi}.{mi}")
                    if alter != int(p.findtext("alter", "0")):
                        changes["pitch_alter"] += 1
                    alt = p.find("alter")
                    if alt is not None:
                        p.remove(alt)
                    if alter:
                        alt = ET.Element("alter")
                        alt.text = str(alter)
                        p.insert(1, alt)
                    # 按记谱八度跟踪临时升降记号。_Track accidentals by written octave.
                    acc = note.find("accidental")
                    if acc is not None:
                        note.remove(acc)
                    if not stop and state.get((step, octave), 0) != alter:
                        acc = ET.Element("accidental")
                        acc.text = {
                            -2: "flat-flat",
                            -1: "flat",
                            0: "natural",
                            1: "sharp",
                            2: "double-sharp",
                        }[alter]
                        after = next(
                            (
                                i
                                for i, c in enumerate(note)
                                if c.tag
                                in {
                                    "time-modification",
                                    "stem",
                                    "notehead",
                                    "staff",
                                    "beam",
                                    "notations",
                                    "lyric",
                                }
                            ),
                            len(note),
                        )
                        note.insert(after, acc)
                    if not stop:
                        state[step, octave] = alter
                elif kind == "drum":
                    step, octave, number = pitch
                    display = note.find("unpitched")
                    if (step, octave) != (
                        display.findtext("display-step"),
                        int(display.findtext("display-octave")),
                    ):
                        raise ValueError(f"Wrong drum alignment at {pi}.{mi}")
                    if number not in labels:
                        ident = f"{part.get('id')}-perc-{number}"
                        si = ET.Element("score-instrument", id=ident)
                        ET.SubElement(si, "instrument-name").text = partdef.findtext(
                            "part-name"
                        )
                        boundary = next(
                            (
                                i
                                for i, e in enumerate(partdef)
                                if e.tag.startswith("midi-")
                            ),
                            len(partdef),
                        )
                        partdef.insert(boundary, si)
                        midi = ET.SubElement(partdef, "midi-instrument", id=ident)
                        ET.SubElement(midi, "midi-channel").text = "10"
                        ET.SubElement(midi, "midi-unpitched").text = str(number + 1)
                        labels[number] = ident
                    inst = note.find("instrument")
                    if inst.get("id") != labels[number]:
                        changes["percussion_instrument"] += 1
                    inst.set("id", labels[number])
                    if octave < 0:
                        # 本谱其他打击乐器未占用 C0。_No other drum uses C0 in this score.
                        # MusicXML 4.0 限定显示八度为 0 至 9。_MusicXML 4.0 limits display-octave to 0–9.
                        if (step, octave, number) != ("C", -1, 0):
                            raise ValueError(
                                "Unsupported out-of-range percussion display position"
                            )
                        display.find("display-octave").text = "0"
                        changes["percussion_C_minus1_to_C0"] += 1
                elif note.find("rest") is None:
                    raise ValueError("ABC rest alignment failed")
                changes["changed_tie_starts"] += (
                    note.find("tie[@type='start']") is not None
                ) != start
                changes["changed_tie_stops"] += (
                    note.find("tie[@type='stop']") is not None
                ) != stop
                notation_ties(note, start, stop)
    # 比对时用 0 号鼓约定的可印刷谱位。_Compare drum 0 at its documented printable staff position.
    for category in ("drum", "tie_starts"):
        adjusted = Counter()
        for key, value in original[category].items():
            if key[-1] == ("C", -1, 0):
                key = (*key[:-1], ("C", 0, 0))
            adjusted[key] += value
        original[category] = adjusted
    records["changes"] = dict(changes)
    return original


def prepare():
    summary = {}
    for source_dir in sorted((ROOT / "sources").glob("*/*")):
        family, piece = source_dir.parts[-2:]
        source = (
            source_dir / "score.musicxml"
            if family == "MusicXML"
            else ROOT / "baseline" / family / piece / "abc_import.musicxml"
        )
        tree = ET.parse(source).getroot()
        tree.set("version", "4.0")
        row = {}
        if family == "SCORES":
            expected = correct_abc(source_dir / "score.abc", tree, row)
            source_header = []
            for line in (source_dir / "score.abc").read_text().splitlines():
                if line.startswith("[V:"):
                    break
                source_header.append(line)
            misc = ET.SubElement(tree.find("identification"), "miscellaneous")
            ET.SubElement(
                misc, "miscellaneous-field", name="SCORES.source-abc-header"
            ).text = "\n".join(source_header)
        else:
            # 旧版 music21 谱重复使用了 ID 'None'。_Older music21 files reused the literal ID 'None'.
            # 在所属分谱内修正，原文件另存。_Resolve each ID within its part and retain the source files separately.
            used = set()
            renamed = 0
            for idx, p in enumerate(tree.findall("part-list/score-part"), 1):
                part = tree.find(f"part[@id='{p.get('id')}']")
                for n in p.findall("score-instrument"):
                    old = n.get("id")
                    if old in used:
                        if old != "None":
                            raise ValueError(f"Unexpected ID collision: {old}")
                        new = f"gold-part-{idx}-instrument"
                        if new in used:
                            raise ValueError(new)
                        n.set("id", new)
                        for link in [
                            *p.findall("midi-instrument"),
                            *part.iter("instrument"),
                        ]:
                            if link.get("id") == old:
                                link.set("id", new)
                        renamed += 1
                    used.add(n.get("id"))
            row["renamed_duplicate_instrument_ids"] = renamed
        out = ROOT / "masters" / family / piece / "score.musicxml"
        out.parent.mkdir(parents=True, exist_ok=True)
        ET.indent(tree, space="  ")
        ET.ElementTree(tree).write(out, xml_declaration=True, encoding="utf-8")
        schema_check(out)
        if family == "SCORES":
            row["abc_to_master"] = compare(expected, xml_events(out), 2)
            assert all(
                r["source"] == r["matched"] == r["returned"]
                for r in row["abc_to_master"].values()
            ), piece
        summary[family + "/" + piece] = row
    (ROOT / "masters/preparation.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1) + "\n"
    )
    return summary


if __name__ == "__main__":
    for k, v in prepare().items():
        print(k, v.get("changes", v.get("renamed_duplicate_instrument_ids")))
