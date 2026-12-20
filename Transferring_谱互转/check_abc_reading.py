"""用指定渲染器核对存档 ABC 的临时变音记号规则。_Check archived ABC accidentals against the reference renderer."""

from collections import defaultdict
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import mido

from abc_source_check import CHUNK, PITCH, abc_events
from native_trial import ROOT


def expand(path):
    rows = defaultdict(list)
    abc_events(path, details=rows)
    numbers = defaultdict(int)

    def measure(chunk):
        voice = int(chunk[1])
        numbers[voice] += 1
        notes = iter(e for e in rows[voice, numbers[voice]] if e[0] != "rest")

        def write(match):
            kind, pitch, *_ = next(notes)
            if kind == "drum":
                step, octave, number = pitch
                alter = (
                    number
                    - (octave + 1) * 12
                    - (0, 2, 4, 5, 7, 9, 11)["CDEFGAB".index(step)]
                )
            else:
                _, alter, _ = pitch
            return (
                "^" * alter if alter > 0 else "_" * (-alter) if alter < 0 else "="
            ) + "".join(match.groups()[1:])

        body = PITCH.sub(write, chunk[2])
        assert next(notes, None) is None
        return f"[V:{voice}]{body}|"

    return (
        "\n".join(
            CHUNK.sub(measure, line) if line.startswith("[V:") else line
            for line in path.read_text().splitlines()
        )
        + "\n"
    )


def events(path):
    data = mido.MidiFile(path)
    return [
        [
            msg.dict()
            for msg in track
            if not msg.is_meta or msg.type not in {"text", "track_name"}
        ]
        for track in data.tracks
    ]


if __name__ == "__main__":
    accepted = (
        ROOT.parent
        / "ABC与MIDI互转基线_abc-midi-baseline/回传复验_20261210_verification/产物_outputs/golden10"
    )
    result = {}
    for piece in sorted(accepted.iterdir()):
        with TemporaryDirectory(dir=ROOT / "baseline") as work:
            work = Path(work)
            source = work / "score.abc"
            source.write_text(expand(piece / "render.abc"))
            subprocess.run(
                ["abc2midi", str(source), "-o", str(work / "score.mid")],
                capture_output=True,
                check=True,
            )
            a, b = events(piece / "render.mid"), events(work / "score.mid")
            result[piece.name] = {
                "same_events": a == b,
                "changed_tracks": [i for i, (x, y) in enumerate(zip(a, b)) if x != y],
            }
    print(result)
    (ROOT / "masters/abc_reading_crosscheck.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )
