"""将量化后的单线条机器转录稿排成易读的五线谱。_Engrave quantized single-line transcriptions as readable staff notation."""

from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from fractions import Fraction
from functools import lru_cache
import xml.etree.ElementTree as ET

from exchange import STEPS, get_pitch
from staff_rests import rebeam
from tonality import attrs_of, pitch_midi
from voice_layout import pitched_lanes, trim_legato_tails

SIMPLE = {
    "chord",
    "pitch",
    "unpitched",
    "instrument",
    "rest",
    "duration",
    "tie",
    "voice",
    "type",
    "dot",
    "beam",
    "notations",
    "staff",
    "stem",
    "accidental",
    "notehead",
}
# 各谱表的第一线与第五线，以 C0 为零点按音级计。_Count the outer staff lines in diatonic steps from C0.
CLEFS = {"G": (30, 38), "F": (18, 26), "C": (24, 32)}
LINES = {"G": "2", "F": "4", "C": "3"}
DRUM_POSITIONS = {
    35: "F4",
    36: "F4",
    37: "C5",
    38: "C5",
    39: "D5",
    40: "C5",
    41: "A4",
    42: "G5",
    43: "A4",
    44: "D4",
    45: "B4",
    46: "G5",
    47: "D5",
    48: "D5",
    49: "A5",
    50: "E5",
    51: "F5",
    52: "A5",
    53: "F5",
    55: "A5",
    57: "A5",
    59: "F5",
}
TYPES = [
    (4, "whole"),
    (2, "half"),
    (1, "quarter"),
    (Fraction(1, 2), "eighth"),
    (Fraction(1, 4), "16th"),
    (Fraction(1, 8), "32nd"),
    (Fraction(1, 16), "64th"),
]


def child(element, tag, value, **attributes):
    n = ET.SubElement(element, tag, attributes)
    n.text = str(value)
    return n


@dataclass(eq=False)
class Event:
    onset: int
    end: int
    position: int
    template: ET.Element
    refs: list
    start: int = 0
    stop: int = 0
    staff: int = 1


@dataclass
class Bar:
    xml: ET.Element
    start: int
    end: int
    meter: tuple
    rests: list = field(default_factory=list)


def extract(part, origins):
    bars, events, linked = [], [], defaultdict(deque)
    div = int(part.findtext("measure/attributes/divisions", "1"))
    if div % 8:
        return None
    time, cursor = (4, 4), 0
    for measure in part.findall("measure"):
        start = last = cursor
        bar = Bar(measure, start, start, time)
        for n in measure:
            if n.tag != "note":
                if n.tag not in {"attributes", "direction", "print", "barline"}:
                    return None
                if n.tag in {"attributes", "direction"} and cursor != start:
                    return None
                if n.tag == "attributes":
                    if (
                        int(n.findtext("divisions", str(div))) != div
                        or n.findtext("staves", "1") != "1"
                    ):
                        return None
                    t = n.find("time")
                    if t is not None:
                        time = int(t.findtext("beats")), int(t.findtext("beat-type"))
                        bar.meter = time
                continue
            if set(n.attrib) - {"attack", "release", "id"} or any(
                c.tag not in SIMPLE for c in n
            ):
                return None
            if (
                any(c.tag != "tied" for c in n.findall("notations/*"))
                or n.findtext("staff", "1") != "1"
            ):
                return None
            duration = int(n.findtext("duration"))
            if n.find("chord") is None:
                last = cursor
                cursor += duration
            refs = list(origins[n]) if origins is not None else []
            pitch = get_pitch(n)
            if pitch is None:
                bar.rests.append((last, last + duration, refs))
                continue
            inst = n.find("instrument")
            ident = (
                ("drum", inst.get("id"))
                if inst is not None and pitch[1] is None
                else ("pitch", pitch_midi(pitch))
                if pitch[1] is not None
                else ("drum", pitch)
            )
            key = n.findtext("voice", "1"), ident
            if n.find("tie[@type='stop']") is not None and linked.get((key, last)):
                ev = linked[key, last].popleft()
                ev.refs.extend(refs)
                ev.end = last + duration + int(n.get("release", "0"))
            else:
                ev = Event(
                    last + int(n.get("attack", "0")),
                    last + duration + int(n.get("release", "0")),
                    7 * pitch[2] + STEPS.index(pitch[0]),
                    n,
                    refs,
                )
                events.append(ev)
            if n.find("tie[@type='start']") is not None:
                linked[key, last + duration].append(ev)
        bar.end = cursor
        bars.append(bar)
    if any(b.start == b.end for b in bars):
        return None
    return div, bars, events


def nearest(tick, grid):
    low = tick // grid * grid
    return min(
        (low, low + grid), key=lambda p: (abs(tick - p), -(p & -p) if p else -(10**9))
    )


def quantize(events, div, bars):
    grid = div // 4
    onsets = sorted({ev.onset for ev in events})
    # 保留有意演奏的快速音群。_Preserve deliberate fast runs.
    # 仅在起音顺序不变时对齐网格。_Snap onsets to the grid only if their order is preserved.
    fixed = {}
    for t in onsets:
        fixed[t] = nearest(t, grid)
    for a, b in zip(onsets, onsets[1:]):
        if nearest(a, grid) >= nearest(b, grid):
            fixed[a], fixed[b] = a, b
    boundaries = sorted({b.start for b in bars} | {bars[-1].end})
    for i, t in enumerate(onsets):
        lo = max(
            boundaries[bisect_right(boundaries, t) - 1],
            fixed[onsets[i - 1]] + 1 if i else 0,
        )
        hi = min(
            boundaries[min(bisect_right(boundaries, t), len(boundaries) - 1)] - 1,
            onsets[i + 1] - 1 if i + 1 < len(onsets) else bars[-1].end - 1,
        )
        if not lo <= fixed[t] <= hi:
            fixed[t] = t
    for ev in events:
        ev.start = fixed[ev.onset]
        nxt = bisect_right(onsets, ev.onset)
        later = onsets[nxt] if nxt < len(onsets) else bars[-1].end
        bar_end = boundaries[
            min(bisect_right(boundaries, ev.onset), len(boundaries) - 1)
        ]
        pulse = ((ev.start // div) + 1) * div
        choices = [nearest(ev.end, grid)]
        # 起音相距较近时可将短间隙并入前音。_For close attacks, extend the first note over a short gap.
        # 间隙最长为附点十六分音符。_Allow gaps up to a dotted sixteenth.
        # 实际收音时间单独保留。_Keep the exact release time separately.
        if ev.end <= later <= ev.end + 3 * grid // 2 and later - ev.onset <= div * 2:
            choices.insert(0, fixed.get(later, later))
        elif ev.end <= min(pulse, bar_end) <= ev.end + grid and ev.start < min(
            pulse, bar_end
        ):
            choices.insert(0, min(pulse, bar_end))
        end = next((s for s in choices if s > ev.start), ev.start + grid)
        if ev.end <= later:
            end = min(end, fixed.get(later, later))
        boundary = boundaries[min(bisect_left(boundaries, ev.end), len(boundaries) - 1)]
        ev.stop = min(boundary, end if end > ev.start else ev.start + grid)


def hand_splits(events, bars):
    starts = [b.start for b in bars]
    pitches = [[] for b in bars]
    for ev in events:
        for i in range(
            bisect_right(starts, ev.start) - 1, bisect_left(starts, ev.stop)
        ):
            pitches[i].append(ev.position)
    splits = range(22, 38)
    prior = {s: 0 for s in splits}
    history = []
    for notes in pitches:
        back, local = {}, {}
        for s in splits:
            cost = 0.06 * abs(s - 28)
            for positions, sign, octaves in (
                ([p for p in notes if p < s], "F", (0, -1, -2)),
                ([p for p in notes if p >= s], "G", (0, 1, 2)),
            ):
                if positions:

                    def score(o):
                        counts = [ledger(p, sign, o) for p in positions]
                        return (
                            max(counts) ** 2
                            + 8 * max(0, max(counts) - 2) ** 2
                            + sum(n * n for n in counts) / len(counts)
                            + 1.8 * abs(o)
                        )

                    cost += min(score(o) for o in octaves)
            val, prev = min((v + abs(old - s) * 0.35, old) for old, v in prior.items())
            back[s] = prev
            local[s] = cost + val
        history.append(back)
        prior = local
    s = min(prior, key=prior.get)
    result = []
    for back in reversed(history):
        result.append(s)
        s = back[s]
    return starts, result[::-1]


def drum_lanes(events, kit, div, bars):
    starts = [b.start for b in bars]
    rows = defaultdict(lambda: defaultdict(list))
    for ev in events:
        instrument = kit[ev.template.find("instrument").get("id")]
        rows[instrument in {35, 36, 44}][ev.start].append(ev)
    lanes = []
    for foot in sorted(rows):
        attacks = rows[foot]
        positions = sorted(attacks)
        for i, pos in enumerate(positions):
            bar = bars[bisect_right(starts, pos) - 1]
            unit = div * 4 // bar.meter[1]
            beat = unit * (3 if bar.meter[1] == 8 and bar.meter[0] % 3 == 0 else 1)
            limit = min(
                positions[i + 1] if i + 1 < len(positions) else bar.end,
                bar.end,
                pos + beat - (pos - bar.start) % beat,
            )
            # 每次击鼓只记一次。_Notate each drum hit once.
            # 采样尾音可持续至下一次击鼓之后。_The sample may ring past the next hit.
            # 用 MusicXML 播放偏移保留尾音。_Preserve that decay with a MusicXML playback offset.
            length = spell(pos - bar.start, limit - bar.start, div, bar.meter, False)[
                0
            ][0]
            for ev in attacks[pos]:
                ev.stop = pos + length
        lanes.append([ev for group in attacks.values() for ev in group])
    return {1: lanes or [[]]}


def wide_sustained_chord(events, div, name):
    """找出换谱号仍难以共用一行谱表的音区。_Find simultaneous registers too far apart for one staff in any clef."""
    changes = defaultdict(Counter)
    for ev in events:
        changes[ev.start][ev.position] += 1
        changes[ev.stop][ev.position] -= 1
    times = sorted(changes)
    active = Counter()
    signs = ("G", "F", "C") if name == "Viola" else ("G", "F")
    for start, stop in zip(times, times[1:]):
        for p, delta in changes[start].items():
            active[p] += delta
            if not active[p]:
                del active[p]
        if len(active) < 2 or stop - start < div // 4:
            continue
        low, high = min(active), max(active)
        if low < 27 and high >= 33 and all(
            max(ledger(low, sign), ledger(high, sign)) > 3 for sign in signs
        ):
            return True
    return False


def arrange(events, name, div, bars, kit, separate=False):
    if kit:
        return drum_lanes(events, kit, div, bars)
    transfers = trim_legato_tails(events, div)
    positions = sorted(ev.position for ev in events)
    by_attack = defaultdict(list)
    for ev in events:
        by_attack[ev.start].append(ev.position)
    split_chords = sum(
        min(ps) < 27 and max(ps) >= 33 and max(ps) - min(ps) >= 14
        for ps in by_attack.values()
    )
    keyboard = "piano" in name.lower() or "organ" in name.lower()
    wide_polyphony = bool(
        positions
        and positions[-1] - positions[0] >= 25
        and sum(len(ps) > 1 for ps in by_attack.values()) >= 4
    )
    grand = bool(
        positions
        and (
            (
                keyboard
                and positions[0] < 27
                and positions[-1] >= 34
                and positions[-1] - positions[0] >= 15
            )
            or split_chords >= 2
            or wide_polyphony
            or (positions[0] <= 22 and positions[-1] >= 34 and wide_sustained_chord(events, div, name))
        )
    )
    if grand:
        starts, splits = hand_splits(events, bars)
        for ev in events:
            ev.staff = (
                2 if ev.position < splits[bisect_right(starts, ev.start) - 1] else 1
            )
    registers = defaultdict(list)
    if separate:
        # 连奏交接时音区分离可能意味着两条旋律。_A register shift in legato playing can indicate two lines.
        # 音阶中的小幅级进不足以判定分声部。_A scale step alone does not justify splitting voices.
        for first, second in transfers:
            low, high = sorted((first.position, second.position))
            if first.staff == second.staff and high - low >= 3:
                registers[first.staff].append((second.start, high, low))
    return {i: pitched_lanes([ev for ev in events if ev.staff == i], div, separate, registers[i])
            for i in range(1, 3 if grand else 2)}


def ledger(position, sign, octaves=0):
    low, high = CLEFS[sign]
    p = position - 7 * octaves
    return max(0, (low - p) // 2, (p - high) // 2)


def align_silence(lane, bars, div):
    """仅移动紧邻静音的起止点。_Adjust only note boundaries next to silence.
    播放偏移保留原起止时间。_Playback offsets preserve the original timing.
    """
    grid = div // 4
    boundaries = {b.start for b in bars} | {bars[-1].end}
    starts, ends = defaultdict(list), defaultdict(list)
    for ev in lane:
        starts[ev.start].append(ev)
        ends[ev.stop].append(ev)
    times = sorted(set(starts) | set(ends) | {b.start for b in bars} | {bars[-1].end})
    active = 0
    for a, b in zip(times, times[1:]):
        active += len(starts[a]) - len(ends[a])
        if active:
            continue
        left, right = a, b
        if starts[b] and b % grid and b not in boundaries:
            right = max(a, b - b % grid)
            for ev in starts[b]:
                ev.start = right
        if ends[a] and a % grid and a not in boundaries:
            left = min(right, a + grid - a % grid)
            for ev in ends[a]:
                ev.stop = left
        if 0 < right - left < grid:
            if ends[a] and a not in boundaries:
                for ev in ends[a]:
                    ev.stop = right
            elif starts[b] and b not in boundaries:
                for ev in starts[b]:
                    ev.start = left


def registers(bars, events, preferred, grand, multiple_voices, fixed_treble):
    signs = [preferred] if grand or fixed_treble else dict.fromkeys([preferred, "G", "F"])
    options = [
        (s, o)
        for s in signs
        for o in (-2, -1, 0, 1, 2)
        if (o == 0 or (s == "G" and (o > 0 or fixed_treble)) or (s == "F" and o < 0))
    ]
    # 小节内的乐句分界也可切换音区。_Allow register changes at phrase boundaries within a bar.
    # 采样贝斯可在一小节内从高音谱表上部跳到低音谱表下部。_Sampled bass can jump from high treble to low bass in one bar.
    changes = defaultdict(list)
    for ev in events:
        changes[ev.start].append((True, ev))
        changes[ev.stop].append((False, ev))
    if multiple_voices:
        # MusicXML 阅读器按声部依次处理。_MusicXML readers process one voice at a time.
        # 小节中途换谱号或八度可能误影响其他声部较早的音。_A mid-bar clef or octave shift can affect earlier notes in other voices.
        starts = [b.start for b in bars]
        changes = defaultdict(list)
        for ev in events:
            for i in range(
                bisect_right(starts, ev.start) - 1, bisect_left(starts, ev.stop)
            ):
                changes[starts[i]].append((True, ev))
    active = set()
    times, history = [], []
    prior = {opt: (0 if opt == (preferred, 0) else 5) for opt in options}
    for t in sorted(changes):
        if multiple_voices:
            active.clear()
        active.difference_update(ev for add, ev in changes[t] if not add)
        held = bool(active)
        entering = [ev for add, ev in changes[t] if add]
        active.update(entering)
        if not entering:
            continue
        ps = [ev.position for ev in active]
        local, back = {}, {}
        for sign, octave in options:
            opt = (sign, octave)
            counts = [ledger(p, sign, octave) for p in ps]
            worst = max(counts)
            cost = sum(n * n for n in counts) / len(counts) + 7 * max(worst - 2, 0) ** 2
            cost += abs(octave) * 1.1 + (0 if sign == preferred else 0.85)
            score, prev = min(
                (
                    v
                    + 13 * (s != sign)
                    + 8 * (o != octave)
                    + 12 * (held and (s, o) != opt),
                    (s, o),
                )
                for (s, o), v in prior.items()
            )
            local[opt] = cost + score
            back[opt] = prev
        times.append(t)
        history.append(back)
        prior = local
    opt = min(prior, key=prior.get)
    path = []
    for back in reversed(history):
        path.append(opt)
        opt = back[opt]
    timeline = dict(zip(times, reversed(path)))
    result = []
    current = next(iter(timeline.values()), (preferred, 0))
    for b in bars:
        current = timeline.get(b.start, current)
        row = {b.start: current}
        for j in range(bisect_right(times, b.start), bisect_left(times, b.end)):
            t = times[j]
            if timeline[t] != current:
                current = timeline[t]
                row[t] = current
        result.append(row)
    return result


@lru_cache(maxsize=4096)
def spell(start, stop, div, meter, rest):
    beat = div * 4 // meter[1] * (3 if meter[1] == 8 and meter[0] % 3 == 0 else 1)
    result = []
    pos = start
    while pos < stop:
        choices = []
        for quarters, typ in TYPES:
            base = Fraction(quarters) * div
            for dots in (0, 1):
                units = base * (Fraction(3, 2) if dots else 1)
                if units.denominator != 1 or not 0 < units <= stop - pos:
                    continue
                length = int(units)
                # 音符从相应细分点起可跨拍。_Notes aligned to their subdivision may cross beats.
                # 休止符应体现拍点。_Group rests to show the pulse.
                # 复拍子可用附点休止。_Allow dotted rests in compound meter.
                if dots and rest and (beat == div or length < beat or pos % beat):
                    continue
                if dots and length < div // 2:
                    continue
                inside = pos // beat == (pos + length - 1) // beat
                aligned = (
                    pos % base == 0 or (inside and (pos % beat) % base == 0)
                ) and (not dots or pos % beat == 0 or inside)
                if not inside and not (aligned and (not rest or pos % beat == 0)):
                    continue
                if inside and not aligned and pos % base and length > div // 4:
                    continue
                choices.append((length, typ, dots))
        if not choices:
            raise ValueError("转录的时值无法按当前拍号拆写。")
        choice = max(choices)
        result.append(choice)
        pos += choice[0]
    return result


def octave_direction(bar, staff, octaves, stop=False):
    direction = ET.SubElement(
        bar, "direction", placement="above" if octaves > 0 else "below"
    )
    t = ET.SubElement(direction, "direction-type")
    ET.SubElement(
        t,
        "octave-shift",
        type="stop" if stop else "down" if octaves > 0 else "up",
        size=str(7 * abs(octaves) + 1),
        number=str(staff),
    )
    child(direction, "staff", staff)


def apply_layout(bar, paths, bar_num, bar_start):
    attrs = attrs_of(bar)
    for c in attrs.findall("clef"):
        attrs.remove(c)
    before = next(
        (
            i
            for i, c in enumerate(attrs)
            if c.tag in {"staff-details", "transpose", "measure-style"}
        ),
        len(attrs),
    )
    if len(paths) > 1 and bar_num == 0:
        s = ET.Element("staves")
        s.text = str(len(paths))
        attrs.insert(before, s)
        before += 1
    for staff, path in paths.items():
        sign, octaves = path[bar_num][bar_start]
        prev = next(reversed(path[bar_num - 1].values())) if bar_num else (None, 0)
        if sign != prev[0]:
            c = ET.Element("clef", {"number": str(staff)} if len(paths) > 1 else {})
            child(c, "sign", sign)
            child(c, "line", LINES.get(sign, "2"))
            attrs.insert(before, c)
            before += 1
        if octaves != prev[1]:
            if prev[1]:
                octave_direction(bar, staff, prev[1], True)
            if octaves:
                octave_direction(bar, staff, octaves)
    if not len(attrs):
        bar.remove(attrs)


def make_note(
    bar,
    ev,
    pos,
    length,
    kind,
    dots,
    staff,
    voice,
    chord,
    origins,
    rest_refs,
    measure_rest,
    kit,
    stem,
):
    n = ET.SubElement(bar, "note")
    if chord:
        ET.SubElement(n, "chord")
    if ev is None:
        ET.SubElement(n, "rest", {"measure": "yes"} if measure_rest else {})
    else:
        src = ev.template
        p = get_pitch(src)
        if p[1] is None:
            idx = src.find("instrument")
            drum = kit.get(idx.get("id") if idx is not None else "", -1)
            letter, octave = DRUM_POSITIONS.get(drum, "B4")
            u = ET.SubElement(n, "unpitched")
            child(u, "display-step", letter)
            child(u, "display-octave", octave)
        else:
            pt = ET.SubElement(n, "pitch")
            child(pt, "step", p[0])
            if p[1]:
                child(pt, "alter", p[1])
            child(pt, "octave", p[2])
        if pos == ev.start and ev.onset != pos:
            n.set("attack", str(ev.onset - pos))
        if pos + length == ev.stop and ev.end != ev.stop:
            n.set("release", str(ev.end - ev.stop))
    child(n, "duration", length)
    ties = (
        []
        if ev is None
        else (["stop"] if pos > ev.start else [])
        + (["start"] if pos + length < ev.stop else [])
    )
    for t in ties:
        ET.SubElement(n, "tie", type=t)
    if ev is not None and ev.template.find("instrument") is not None:
        ET.SubElement(n, "instrument", ev.template.find("instrument").attrib)
    child(n, "voice", voice)
    if kind:
        child(n, "type", kind)
        for _ in range(dots):
            ET.SubElement(n, "dot")
    if ev is not None and stem and kind not in {"whole", "breve", "long"}:
        child(n, "stem", stem)
    if ev and ev.template.find("unpitched") is not None:
        inst = ev.template.find("instrument")
        drum = kit.get(inst.get("id") if inst is not None else "", -1)
        if drum in {42, 44, 46, 49, 51, 52, 53, 55, 57, 59}:
            child(n, "notehead", "x")
    child(n, "staff", staff)
    if ties:
        nt = ET.SubElement(n, "notations")
        for t in ties:
            tied = ET.SubElement(nt, "tied", type=t)
            if stem:
                tied.set("placement", "above" if stem == "up" else "below")
    if origins is not None:
        origins[n] = ev.refs if ev else rest_refs
    return n


def change_register(xml, staff, old, new, grand):
    if old[0] != new[0]:
        a = ET.SubElement(xml, "attributes")
        c = ET.SubElement(a, "clef", {"number": str(staff)} if grand else {})
        child(c, "sign", new[0])
        child(c, "line", LINES[new[0]])
    if old[1] != new[1]:
        if old[1]:
            octave_direction(xml, staff, old[1], True)
        if new[1]:
            octave_direction(xml, staff, new[1])


def write_lane(bar, row, div, staff, voice, primary, origins, kit, path, grand, stem, continues):
    points = {bar.start, bar.end}
    starts, stops = defaultdict(list), defaultdict(list)
    for ev in row:
        left, right = max(bar.start, ev.start), min(bar.end, ev.stop)
        starts[left].append(ev)
        stops[right].append(ev)
        points.update((left, right))
    if primary:
        points.update(path)
    state = path[bar.start]
    points = sorted(points)
    sounding = set()
    beam_run = []
    beat = Fraction(4, bar.meter[1]) * (
        3 if bar.meter[1] == 8 and bar.meter[0] % 3 == 0 else 1
    )
    beam_start = bar.start
    for pos, end in zip(points, points[1:]):
        if primary and pos != bar.start and pos in path:
            change_register(bar.xml, staff, state, path[pos], grand)
            state = path[pos]
        sounding.difference_update(stops[pos])
        sounding.update(starts[pos])
        notes = sorted(sounding, key=lambda ev: (ev.position, ev.onset, ev.refs[:1]))
        skip_rest = (not primary if kit else stem and end == bar.end and not continues)
        if not notes and skip_rest:
            rebeam(beam_run, Fraction(beam_start - bar.start, div), beat, div)
            beam_run = []
            beam_start = end
            f = ET.SubElement(bar.xml, "forward")
            child(f, "duration", end - pos)
            child(f, "voice", voice)
            child(f, "staff", staff)
            continue
        full_rest = not notes and pos == bar.start and end == bar.end
        tail = 0
        if (
            not notes
            and not full_rest
            and end == bar.end
            and (end - bar.start) % (div // 4)
        ):
            # 有些 MIDI 轨在细分拍中途结束，后接空小节。_Some MIDI tracks end mid-subdivision before empty bars.
            # 游标保留尾部静音时长，谱面省去三十二分休止。_Advance through the silent tail without printing a 32nd rest.
            tail = min(end - pos, (end - bar.start) % (div // 4))
        pieces = (
            [(end - pos, None, 0)]
            if full_rest
            else spell(
                pos - bar.start, end - tail - bar.start, div, bar.meter, not notes
            )
        )
        for length, kind, dots in pieces:
            rest_refs = (
                next(
                    (
                        refs
                        for a, b, refs in bar.rests
                        if a == pos and b == pos + length
                    ),
                    [],
                )
                if not notes
                else []
            )
            group = [
                make_note(
                    bar.xml,
                    ev,
                    pos,
                    length,
                    kind,
                    dots,
                    staff,
                    voice,
                    i > 0,
                    origins,
                    rest_refs,
                    full_rest,
                    kit,
                    stem,
                )
                for i, ev in enumerate(notes or [None])
            ]
            beam_run.append(group)
            pos += length
        if tail:
            f = ET.SubElement(bar.xml, "forward")
            child(f, "duration", tail)
            child(f, "voice", voice)
            child(f, "staff", staff)
    rebeam(beam_run, Fraction(beam_start - bar.start, div), beat, div)


def project(part, definition, origins, *, separate=False):
    parsed = extract(part, origins)
    if parsed is None:
        return False
    div, bars, events = parsed
    quantize(events, div, bars)
    name = definition.findtext("part-name", "")
    first = part.findtext("measure/attributes/clef/sign", "G")
    kit = {
        i.get("id"): int(i.findtext("midi-unpitched")) - 1
        for i in definition.findall("midi-instrument")
        if i.find("midi-unpitched") is not None
    }
    if any(
        ev.template.find("unpitched") is not None
        and (
            ev.template.find("instrument") is None
            or ev.template.find("instrument").get("id") not in kit
        )
        for ev in events
    ):
        return False
    staves = arrange(events, name, div, bars, kit, separate)
    fixed_treble = len(staves) == 1 and name in {"Flute", "Oboe", "Trumpet", "Muted Trumpet", "Alto Sax"}
    paths, by_bar = {}, defaultdict(list)
    boundaries = [b.start for b in bars]
    for staff, lanes in staves.items():
        for lane in lanes:
            align_silence(lane, bars, div)
        preferred = (
            ("G" if staff == 1 else "F")
            if len(staves) > 1
            else (first if first in CLEFS else "G")
        )
        if fixed_treble:
            preferred = "G"
        elif name == "Viola" and len(staves) == 1:
            preferred = "C"
        paths[staff] = (
            [{b.start: ("percussion", 0)} for b in bars]
            if kit
            else registers(
                bars,
                [ev for lane in lanes for ev in lane],
                preferred,
                len(staves) > 1,
                len(lanes) > 1,
                fixed_treble,
            )
        )
        for j, lane in enumerate(lanes):
            for ev in lane:
                for i in range(
                    bisect_right(boundaries, ev.start) - 1,
                    bisect_left(boundaries, ev.stop),
                ):
                    by_bar[i, staff, j].append(ev)
    for i, bar in enumerate(bars):
        xml = bar.xml
        endings = [c for c in xml if c.tag == "barline"]
        xml[:] = [c for c in xml if c.tag not in {"note", "barline"}]
        apply_layout(xml, paths, i, bar.start)
        first_lane = True
        for staff, lanes in staves.items():
            active = [j for j in range(len(lanes)) if by_bar.get((i, staff, j))]
            if kit and 0 not in active:
                active.insert(0, 0)
            for index, j in enumerate(active or [0]):
                row = by_bar[i, staff, j]
                if not first_lane:
                    child(ET.SubElement(xml, "backup"), "duration", bar.end - bar.start)
                first_lane = False
                write_lane(
                    bar,
                    row,
                    div,
                    staff,
                    1 + j + 4 * (staff - 1),
                    index == 0,
                    origins,
                    kit,
                    paths[staff][i],
                    len(paths) > 1,
                    ("up" if j % 2 == 0 else "down") if len(active) > 1 and not kit else None,
                    bool(by_bar.get((i + 1, staff, j))),
                )
        if i == len(bars) - 1:
            for staff, path in paths.items():
                octaves = next(reversed(path[i].values()))[1]
                if octaves:
                    octave_direction(xml, staff, octaves, True)
        xml.extend(endings)
    return True


def distinguish_parts(root):
    defs = root.findall("part-list/score-part")
    totals = Counter(d.findtext("part-name") for d in defs)
    seen = Counter()
    for d in defs:
        name = d.findtext("part-name")
        if totals[name] > 1:
            seen[name] += 1
            d.find("part-name").text = f"{name} {seen[name]}"
            abbr = d.find("part-abbreviation")
            if abbr is not None:
                abbr.text = f"{abbr.text or name} {seen[name]}"
