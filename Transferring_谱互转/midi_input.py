"""用 abcmidi 量化标准 MIDI 并转成 MusicXML。_Quantize standard MIDI with abcmidi and convert it to MusicXML.
逐一匹配原演奏的起音。_Match the resulting onsets to the performance one by one.
"""

import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from bisect import bisect_right
from collections import defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory

import mido
from masters import schema_check
from native_input import import_text
from tonality import from_name, measure_length, resolve

SCRIPTS = Path(__file__).resolve().parent / "tools/midi-baseline"
MIDI_SUFFIXES = {".mid", ".midi"}
MAX_NOTES = 35_000
MAX_PARTS = 64


@dataclass
class Hit:
    tick: int
    note: int
    velocity: int
    order: int
    end: int = 0


def load_smf(source):
    """解析前检查各轨道块的字节边界。_Check each track chunk’s byte boundaries before parsing.
    仅支持 PPQN 计时的 0 型和 1 型。_Accept only MIDI types 0 and 1 with PPQN timing.
    """
    if source.stat().st_size > 8 * 1024**2:
        raise ValueError("单份 MIDI 最多 8 MiB。")
    with source.open("rb") as f:
        h = f.read(14)
        if len(h) != 14 or h[:4] != b"MThd":
            raise ValueError("文件没有标准 MIDI 文件头，请上传 .mid 或 .midi 原件。")
        size, kind, tracks, ppqn = struct.unpack(">IHHH", h[4:])
        if kind not in (0, 1):
            raise ValueError(
                "支持标准 MIDI 0 型和 1 型。2 型含独立序列，请按曲目分别导出。"
            )
        if ppqn == 0 or ppqn & 0x8000:
            raise ValueError(
                "此 MIDI 使用绝对帧时间，请以每四分音符脉冲数（PPQN）导出。"
            )
        if size != 6 or not tracks or (kind == 0 and tracks != 1):
            raise ValueError("MIDI 文件头或音轨数有误。")
        extent = source.stat().st_size
        for _ in range(tracks):
            head = f.read(8)
            if len(head) != 8 or head[:4] != b"MTrk":
                raise ValueError("MIDI 音轨缺失或文件已截断。")
            length = int.from_bytes(head[4:], "big")
            if f.tell() + length > extent:
                raise ValueError("MIDI 音轨长度超出文件，请检查上传的原件。")
            f.seek(length, 1)
    try:
        return mido.MidiFile(source, charset="latin1")
    except (OSError, EOFError, ValueError, KeyError, IndexError) as exc:
        raise ValueError("MIDI 事件无法解析，请检查文件是否完整。") from exc


def read_performance(mid):
    """将各轨增量时间累加成绝对 tick。_Sum each track’s delta times into absolute ticks.
    统一收集拍号、调号、速度和发声事件。_Collect meters, keys, tempos, and played notes across tracks.
    """
    messages = []
    meters, keys, tempos = {0: (4, 4)}, {}, {0: 500000}
    for track_idx, track in enumerate(mid.tracks):
        tick = port = 0
        for i, msg in enumerate(track):
            tick += msg.time
            if msg.type == "midi_port":
                port = msg.port
            elif msg.type == "time_signature":
                if msg.numerator < 1 or msg.denominator > 64:
                    raise ValueError("MIDI 拍号超出可排谱范围。")
                meters[tick] = (msg.numerator, msg.denominator)
            elif msg.type == "key_signature":
                from_name(msg.key)
                keys[tick] = msg.key
            elif msg.type == "set_tempo":
                if msg.tempo <= 0:
                    raise ValueError("MIDI 含无效的速度事件。")
                tempos[tick] = msg.tempo
            elif msg.type in {"note_on", "note_off", "program_change"}:
                messages.append((tick, track_idx, i, port, msg))
                if len(messages) > 4 * MAX_NOTES:
                    raise ValueError("MIDI 音符和音色事件过多，请按乐章拆分。")
    programs, lanes = {}, defaultdict(list)
    active = defaultdict(deque)
    repaired = orphan = count = 0
    for order, (tick, track_idx, _, port, msg) in enumerate(
        sorted(messages, key=lambda rec: rec[:3])
    ):
        channel = port, msg.channel
        if msg.type == "program_change":
            programs[channel] = msg.program
            continue
        # 按起音时的音轨和音色分组。_Group notes by track and program at onset.
        # 按端口、通道和音高匹配止音。_Match note-offs by port, channel, and pitch.
        # 这样换音色也不会丢音。_This keeps notes across program changes.
        # 同音重叠时按起音先后关闭。_Release overlapping unisons in onset order.
        key = (*channel, msg.note)
        if msg.type == "note_on" and msg.velocity:
            count += 1
            if count > MAX_NOTES:
                raise ValueError("单次最多处理 35,000 个 MIDI 起音，请按乐章拆分。")
            hit = Hit(tick, msg.note, msg.velocity, order)
            lanes[track_idx, port, msg.channel, programs.get(channel, 0)].append(hit)
            active[key].append(hit)
        elif active[key]:
            hit = active[key].popleft()
            hit.end = max(hit.tick + 1, tick)
        else:
            orphan += 1
    if not count:
        raise ValueError("这份 MIDI 没有音符起音，请选择含演奏音轨的文件。")
    if len(lanes) > MAX_PARTS:
        raise ValueError("MIDI 拆分后超过 64 个声部，请按乐章或乐器组拆分。")
    last_tick = max(sum(m.time for m in t) for t in mid.tracks)
    for hits in active.values():
        for hit in hits:
            hit.end = max(hit.tick + 1, last_tick)
            repaired += 1
    end = max(h.end for hits in lanes.values() for h in hits)
    ppqn = mid.ticks_per_beat
    meter_ticks = sorted(t for t in meters if t < end)
    part_bars = sum(
        1 + F((stop - start) * meters[start][1], 4 * ppqn * meters[start][0])
        for start, stop in zip(meter_ticks, meter_ticks[1:] + [end])
    ) * len(lanes)
    if part_bars > MAX_NOTES:
        raise ValueError("MIDI 的音轨和小节跨度过大，请按乐章拆分。")
    return sorted(lanes.items()), meters, keys, tempos, repaired, orphan


def quantizer_input(path, ppqn, lanes, meter, tempo):
    # 先按固定拍号量化。_Quantize with a fixed meter first.
    # 再从指挥轨恢复转调、变拍和小节内变速。_Restore key, meter, and mid-bar tempo changes from the conductor track.
    score = mido.MidiFile(type=1, ticks_per_beat=ppqn)
    conductor = score.add_track()
    conductor.extend(
        [
            mido.MetaMessage(
                "time_signature", numerator=meter[0], denominator=meter[1]
            ),
            mido.MetaMessage("set_tempo", tempo=tempo),
        ]
    )
    for (_, _, channel, program), hits in lanes:
        track = score.add_track()
        track.append(mido.Message("program_change", channel=channel, program=program))
        events = []
        for hit in hits:
            events.extend(
                [
                    (hit.tick, 1, hit.order, hit.note, hit.velocity),
                    (hit.end, 0, hit.order, hit.note, 0),
                ]
            )
        previous = 0
        # 同一 tick 先止音再起音。_Process note-offs before note-ons at the same tick.
        # 避免将重复音误读成和弦。_This prevents repeated notes from appearing as chords.
        for tick, on, _, note, velocity in sorted(events):
            track.append(
                mido.Message(
                    "note_on" if on else "note_off",
                    channel=channel,
                    note=note,
                    velocity=velocity,
                    time=tick - previous,
                )
            )
            previous = tick
    score.save(path)


def structural_map(meters, keys, ppqn, end):
    """将结构事件对齐到八分之一个四分音符的网格。_Align structural events to eighths of a quarter note.
    用字符串传递分数，避免浮点误差累积。_Pass fractions as strings to avoid floating-point drift.
    """

    def grid(t):
        return F(round(F(t * 8, ppqn)), 8)

    meter_map = {grid(t): m for t, m in sorted(meters.items()) if t < end}
    snapped_keys = {grid(t): k for t, k in sorted(keys.items()) if t < end}
    key_map = {}
    previous = None
    for position, key in snapped_keys.items():
        if key != previous:
            key_map[position] = key
            previous = key
    changes = dict(meter_map)
    meter_times = sorted(meter_map)
    for t in key_map:
        i = bisect_right(meter_times, t) - 1
        start = meter_times[i]
        n, d = meter_map[start]
        length = F(4 * n, d)
        if (t - start) % length:
            # 文本谱只在小节开头标调号。_Text scores mark keys only at bar starts.
            # 遇小节内转调，拆成两个不完整小节。_Split a bar at a key change into two partial bars.
            # 在原下个强拍处恢复拍号，避免错位。_Restore the meter on the next original downbeat to keep bars aligned.
            changes[t] = (n, d)
            resume = start + ((t - start) // length + 1) * length
            if i + 1 == len(meter_times) or resume < meter_times[i + 1]:
                changes[resume] = (n, d)
    return {
        "meters": [[str(t), n, d] for t, (n, d) in sorted(changes.items())],
        "keys": [[str(t), k] for t, k in sorted(key_map.items())],
    }


def apply_instruments(root, lanes):
    definitions = root.findall("part-list/score-part")
    if len(definitions) != len(lanes):
        raise ValueError("原始 MIDI 与转换后的声部数量不一致。")
    for definition, ((_, port, channel, program), _) in zip(
        definitions, lanes, strict=True
    ):
        inst = definition.find("score-instrument")
        if inst is None:
            inst = ET.SubElement(
                definition, "score-instrument", id=definition.get("id") + "-I1"
            )
            ET.SubElement(inst, "instrument-name").text = definition.findtext(
                "part-name", "Instrument"
            )
        parts = definition.findall("midi-instrument")
        if not parts:
            parts = [ET.SubElement(definition, "midi-instrument", id=inst.get("id"))]
        if port:
            device = ET.Element("midi-device", port=str(port + 1))
            definition.insert(list(definition).index(parts[0]), device)
        for midi in parts:
            ch = midi.find("midi-channel")
            if ch is None:
                ch = ET.Element("midi-channel")
                midi.insert(0, ch)
            ch.text = str(channel + 1)
            prog = midi.find("midi-program")
            if prog is None:
                prog = ET.Element("midi-program")
                midi.insert(list(midi).index(ch) + 1, prog)
            prog.text = str(program + 1)


def tempo_map(root, tempos, ppqn):
    part = root.find("part")
    bars = part.findall("measure")
    starts = []
    pos = F()
    div = 1
    for bar in bars:
        for direction in bar.findall("direction"):
            if direction.find("direction-type/metronome") is not None:
                bar.remove(direction)
        div = int(bar.findtext("attributes/divisions", str(div)))
        starts.append((pos, div))
        pos += measure_length(bar, div)
    positions = [start for start, _ in starts]
    last = None
    for tick, us in sorted(tempos.items()):
        if us == last:
            continue
        last = us
        beat = F(tick, ppqn)
        if beat >= pos:
            break
        i = bisect_right(positions, beat) - 1
        bar = bars[i]
        bpm = f"{60_000_000 / us:.6f}".rstrip("0").rstrip(".")
        direction = ET.Element("direction", placement="above")
        dt = ET.SubElement(direction, "direction-type")
        if tick == 0 or len(tempos) <= 12:
            metro = ET.SubElement(dt, "metronome")
            ET.SubElement(metro, "beat-unit").text = "quarter"
            ET.SubElement(metro, "per-minute").text = bpm
        else:
            ET.SubElement(dt, "other-direction", {"print-object": "no"}).text = "tempo"
        delta = (beat - positions[i]) * starts[i][1]
        if delta:
            ET.SubElement(
                direction, "offset", sound="yes"
            ).text = f"{float(delta):.8f}".rstrip("0").rstrip(".")
        ET.SubElement(direction, "sound", tempo=bpm)
        bar.insert(
            next((j for j, c in enumerate(bar) if c.tag == "note"), len(bar)), direction
        )


def compare_attacks(root, lanes, master, ppqn):
    """按分谱和音高一对一匹配起音。_Match onsets one to one by part and pitch.
    容差为正负八分之一个四分音符。_Allow a tolerance of ±1/8 of a quarter note.
    不评估音长和力度。_Ignore duration and velocity.
    """
    from verify_display import performance

    actual, _ = performance(master)
    actual_notes = defaultdict(list)
    drums = {
        i.get("id"): int(i.findtext("midi-unpitched")) - 1
        for i in root.findall(".//midi-instrument")
        if i.find("midi-unpitched") is not None
    }
    for (part, _, _, sound, on, _), count in actual.items():
        pitch = sound[1] if sound[0] == "pitch" else drums[sound[-1]]
        actual_notes[part, pitch].extend([on] * count)
    expected = defaultdict(list)
    for part, (_, hits) in zip(root.findall("part"), lanes, strict=True):
        for hit in hits:
            expected[part.get("id"), hit.note].append(F(hit.tick, ppqn))
    matched = 0
    for key, starts in expected.items():
        target = sorted(actual_notes[key])
        i = 0
        for start in sorted(starts):
            while i < len(target) and target[i] < start - F(1, 8):
                i += 1
            if i < len(target) and target[i] <= start + F(1, 8):
                matched += 1
                i += 1
    return {
        "sourceNotes": sum(map(len, expected.values())),
        "scoreNotes": sum(actual.values()),
        "matchedEighthBeat": matched,
    }


def import_midi(source, dest, choice="auto", title=None):
    mid = load_smf(source)
    lanes, meters, keys, tempos, repaired, orphan = read_performance(mid)
    end = max(h.end for _, hits in lanes for h in hits)
    reference = structural_map(meters, keys, mid.ticks_per_beat, end)
    with TemporaryDirectory(dir=dest.parent, prefix=".midi-") as folder:
        work = Path(folder)
        cleaned, raw, canonical = (
            work / "input.mid",
            work / "raw.abc",
            work / "score.abc",
        )
        quantizer_input(cleaned, mid.ticks_per_beat, lanes, meters[0], tempos[0])
        # 只复用原驱动的量化参数。_Reuse only the original driver’s quantization settings.
        # 子进程沿用项目解释器，读写限本次任务。_Use the project interpreter and confine subprocess I/O to this job.
        sys.path.insert(0, str(SCRIPTS))
        try:
            from toolabc_driver_20261021 import FLAGS
        finally:
            sys.path.pop(0)
        with (work / "conversion.log").open("w+b") as log:
            try:
                subprocess.run(
                    ["midi2abc", str(cleaned), *FLAGS, "-noly", "-o", str(raw)],
                    stdout=log,
                    stderr=log,
                    check=True,
                    timeout=45,
                )
                if raw.stat().st_size > 8 * 1024**2:
                    raise ValueError("转录谱过大，请按乐章拆分。")
                subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(SCRIPTS / "toolabc_canonicalize_20261021.py"),
                        raw,
                        cleaned,
                        canonical,
                        work / "voices.json",
                    ],
                    stdout=log,
                    stderr=log,
                    check=True,
                    timeout=50,
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                log.seek(max(0, log.tell() - 4096))
                print(log.read().decode(errors="replace"), file=sys.stderr)
                raise ValueError(
                    "MIDI 节奏或声部转录未能完成，请检查原件或按乐章拆分。"
                ) from exc
        imported = work / "imported.musicxml"
        import_text(canonical, imported)
        if imported.stat().st_size > 48 * 1024**2:
            raise ValueError("转录谱过大，请按乐章拆分。")
        root = ET.parse(imported).getroot()
        if sum(1 for _ in root.iter("note")) > MAX_NOTES:
            raise ValueError("转录超过 35,000 个记谱符号，请按乐章拆分。")
        apply_instruments(root, lanes)
        label = root.find("movement-title")
        if label is None:
            label = ET.Element("movement-title")
            root.insert(0, label)
        label.text = " ".join((title or source.stem).split())[:130]
        ET.ElementTree(root).write(imported, encoding="utf-8", xml_declaration=True)
        corrected = work / "corrected.musicxml"
        # 先按原拍号重建小节。_Rebuild bars from the original meters first.
        # 再按小节内偏移写入变速事件。_Then write tempo changes at their offsets within each bar.
        tone = resolve(imported, corrected, choice, midi_reference=reference)
        score = ET.parse(corrected)
        tempo_map(score.getroot(), tempos, mid.ticks_per_beat)
        candidate = work / "final.musicxml"
        score.write(candidate, encoding="utf-8", xml_declaration=True)
        schema_check(candidate)
        metrics = compare_attacks(score.getroot(), lanes, candidate, mid.ticks_per_beat)
        metrics.update(
            type=mid.type,
            tracks=len(mid.tracks),
            parts=len(lanes),
            ppqn=mid.ticks_per_beat,
            closedNotes=repaired,
            orphanOffs=orphan,
        )
        candidate.replace(dest)
    return tone, metrics
