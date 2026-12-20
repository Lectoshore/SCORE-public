"""从 MusicXML 谱面坐标和完整节奏线对齐声部。_Align voices using MusicXML positions and complete rhythmic lines."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
import xml.etree.ElementTree as ET

from exchange import reset_length_notation


@dataclass
class Event:
    notes: list
    staff: int
    voice: str
    stem: str
    x: float
    old: F
    length: F
    pitch: bool
    column: int = -1
    physical: F | None = None
    printed_voice: int | None = None


def read_bar(bar, div, part_index):
    cursor = last = F()
    events = []
    for n in bar:
        length = F(int(n.findtext("duration", "0")), div)
        if n.tag in {"backup", "forward"}:
            cursor += length * (-1 if n.tag == "backup" else 1)
        elif n.tag == "note":
            if n.find("grace") is not None or n.find("cue") is not None:
                return None
            if n.find("chord") is not None:
                if not events or events[-1].length != length:
                    return None
                events[-1].notes.append(n)
                continue
            last = cursor
            cursor += length
            if not length:
                return None
            if n.get("default-x") is None:
                if n.find("pitch") is not None:
                    return None
                if n.get("print-object") == "no":
                    continue
                if (
                    n.find("rest") is not None
                    and n.find("rest").get("measure") == "yes"
                ):
                    continue
                return None
            events.append(
                Event(
                    [n],
                    int(n.findtext("staff", "1")),
                    n.findtext("voice", "1"),
                    n.findtext("stem", ""),
                    float(n.get("default-x")),
                    last,
                    length,
                    n.find("rest") is None,
                )
            )
    return events


def metric_times(events_by_part, meter):
    all_events = sorted(
        (e for es in events_by_part.values() for e in es), key=lambda e: e.x
    )
    if len(all_events) < 2 or len(all_events) > 500:
        return
    columns = []
    for e in all_events:
        displaced = bool(
            columns
            and e.x - columns[-1][0].x <= 12.1
            and any(
                other.voice != e.voice and other.old == e.old and other.staff == e.staff
                for other in columns[-1]
            )
        )
        if not columns or e.x - columns[-1][0].x > 3.0 and not displaced:
            columns.append([])
        e.column = len(columns) - 1
        columns[-1].append(e)
    end = len(columns)
    support = [Counter() for _ in range(end + 1)]
    relations = set()
    by_staff = defaultdict(list)
    for pi, es in events_by_part.items():
        for e in es:
            by_staff[pi, e.staff].append(e)
    for es in by_staff.values():
        for e in es:
            if e.physical is not None:
                support[e.column][e.physical] += 35
        lanes = [(es, 5), ([e for e in es if e.pitch], 4)]
        for v in {e.voice for e in es}:
            lanes.append(([e for e in es if e.voice == v], 3))
        for stem in ("up", "down"):
            lanes.append(([e for e in es if e.stem == stem], 2))
        seen = set()
        for group, weight in lanes:
            group = sorted(group, key=lambda e: e.column)
            if not group or len({e.column for e in group}) != len(group):
                continue
            identity = tuple((e.column, e.length) for e in group)
            if identity in seen:
                continue
            seen.add(identity)
            total = sum((e.length for e in group), F())
            if total == meter:
                t = F()
                for e in group:
                    support[e.column][t] += weight
                    t += e.length
            for e, b in zip(group, group[1:]):
                if e.stem and b.stem and e.stem != b.stem and weight != 5:
                    continue
                relations.add((e.column, b.column, e.length))
    # 至少一种独立读法填满整小节时才调整时点。_Retime only if one independent reading fills the bar.
    if not any(support[:end]):
        return
    support[0][F()] += 25
    support[end][meter] += 25
    anchors = {}
    for i, votes in enumerate(support):
        if votes:
            best = votes.most_common(2)
            if len(best) == 1 or best[0][1] > best[1][1]:
                anchors[i] = best[0][0]
    if (
        list(anchors.values()) != sorted(set(anchors.values()))
        or 0 not in anchors
        or end not in anchors
    ):
        return
    # 在已知锚点间沿节奏线双向推算边界。_Infer boundaries in both directions between known anchors on each line.
    for _ in range(3):
        proposed = defaultdict(Counter)
        for i, j, d in relations:
            if i in anchors and j not in anchors:
                proposed[j][anchors[i] + d] += 1
            if j in anchors and i not in anchors:
                proposed[i][anchors[j] - d] += 1
        added = False
        for k, v in sorted(proposed.items(), key=lambda pair: -max(pair[1].values())):
            lo = max((i for i in anchors if i < k), default=0)
            hi = min((i for i in anchors if i > k), default=end)
            allowed = [
                (count, t) for t, count in v.items() if anchors[lo] < t < anchors[hi]
            ]
            if not allowed:
                continue
            allowed.sort(reverse=True)
            if len(allowed) > 1 and allowed[0][0] == allowed[1][0]:
                continue
            anchors[k] = allowed[0][1]
            added = True
        if not added:
            break
    # 歧义列沿用两锚点间得票最多的识别时点。_Keep the top OMR vote between anchors for ambiguous columns.
    for i, row in enumerate(columns):
        if i in anchors:
            continue
        lo = max(k for k in anchors if k < i)
        hi = min(k for k in anchors if k > i)
        candidates = Counter(e.old for e in row if anchors[lo] < e.old < anchors[hi])
        if not candidates and i + 1 in anchors and i - 1 in anchors:
            from_left = {anchors[i - 1] + e.length for e in columns[i - 1]}
            from_right = {anchors[i + 1] - e.length for e in row}
            joint = from_left & from_right
            candidates.update(
                t
                for t in (joint or from_left | from_right)
                if anchors[lo] < t < anchors[hi]
            )
        if not candidates:
            return
        best = candidates.most_common(2)
        if len(best) > 1 and best[0][1] == best[1][1]:
            return
        anchors[i] = best[0][0]
    if any(anchors[e.column] + e.length > meter for e in all_events):
        return
    return anchors


def rewrite(bar, events, times, div, force=False):
    if not events or not force and all(e.old == times[e.column] for e in events):
        return False
    if any((times[e.column] * div).denominator != 1 for e in events):
        return False
    # 重写各声部时保持演奏指示的绝对时点。_Keep directions at their absolute times when rewriting voices.
    cursor = F()
    offsets = []
    for n in bar:
        if n.tag == "attributes" and cursor != 0:
            return False
        if n.tag in {"direction", "harmony", "sound"} and cursor != 0:
            offsets.append((n, int(cursor * div) + int(n.findtext("offset", "0"))))
        if n.tag == "figured-bass" and cursor:
            return False
        if n.tag in {"note", "backup", "forward"} and n.find("chord") is None:
            cursor += F(int(n.findtext("duration", "0")), div) * (
                -1 if n.tag == "backup" else 1
            )
    by_staff = defaultdict(list)
    for e in events:
        by_staff[e.staff].append(e)
    streams = []
    for staff, es in sorted(by_staff.items()):
        multiple = any(
            times[a.column] < times[b.column] + b.length
            and times[b.column] < times[a.column] + a.length
            for j, a in enumerate(es)
            for b in es[j + 1 :]
        )
        lanes = [[], []] if multiple else [[]]
        # 先按发声音符划分声部，再填入对应的休止符。_Assign sounding notes to voices before placing their rests.
        for e in sorted(
            es,
            key=lambda n: (
                not n.pitch,
                times[n.column],
                not bool(n.stem),
                n.stem == "down",
                -n.length,
            ),
        ):
            t = times[e.column]
            allowed = [
                i
                for i, lane in enumerate(lanes)
                if all(t >= b + d or t + e.length <= b for b, d, _ in lane)
            ]
            preferred = 0
            if multiple:
                if e.printed_voice is not None:
                    preferred = e.printed_voice - 1
                elif e.stem in {"up", "down"}:
                    preferred = int(e.stem == "down")
                elif e.voice.isdigit():
                    preferred = (int(e.voice) - 1) % 4
            if preferred in allowed:
                idx = preferred
            elif preferred == len(lanes) and preferred < 2:
                idx = preferred
            else:
                idx = allowed[0] if allowed else len(lanes)
            if idx == len(lanes):
                lanes.append([])
            lanes[idx].append((t, e.length, e))
        if len(lanes) > 4:
            return False
        streams.extend(
            (
                staff,
                str(1 + (staff - 1) * 4 + i),
                sorted(lane, key=lambda v: (v[0], v[1] != 0, v[2].x)),
            )
            for i, lane in enumerate(lanes)
            if lane
        )
    for node, ticks in offsets:
        offset = node.find("offset")
        if offset is None:
            offset = ET.Element("offset")
            pos = next(
                (
                    i
                    for i, c in enumerate(node)
                    if c.tag
                    in {"footnote", "level", "voice", "staff", "sound", "listening"}
                ),
                len(node),
            )
            node.insert(pos, offset)
        offset.text = str(ticks)
    for n in list(bar):
        if n.tag in {"note", "backup", "forward"}:
            bar.remove(n)
    ending = [
        n for n in bar.findall("barline") if n.get("location", "right") == "right"
    ]
    for n in ending:
        bar.remove(n)
    for i, (staff, voice, lane) in enumerate(streams):
        if i:
            backup = ET.SubElement(bar, "backup")
            ET.SubElement(backup, "duration").text = str(int(cursor * div))
        cursor = F()
        for start, dur, e in lane:
            if start > cursor:
                rest = ET.SubElement(
                    bar, "note", {"print-object": "no", "print-spacing": "no"}
                )
                ET.SubElement(rest, "rest")
                ET.SubElement(rest, "duration").text = str(int((start - cursor) * div))
                ET.SubElement(rest, "voice").text = voice
                try:
                    reset_length_notation(rest, start - cursor)
                except ValueError:
                    pass
                if len(by_staff) > 1 or e.notes[0].find("staff") is not None:
                    ET.SubElement(rest, "staff").text = str(staff)
            for n in e.notes:
                v = n.find("voice")
                if v is not None:
                    v.text = voice
                bar.append(n)
            cursor = start + dur
    bar.extend(ending)
    return True


def align_staff(root, evidence=None):
    parts = root.findall("part")
    bars = [p.findall("measure") for p in parts]
    divisions = [1] * len(parts)
    meters = [None] * len(parts)
    changes = []
    for idx in range(max(map(len, bars))):
        groups = {}
        revised = set()
        for pi, row in enumerate(bars):
            if idx >= len(row):
                continue
            bar = row[idx]
            divisions[pi] = int(
                bar.findtext("attributes/divisions", str(divisions[pi]))
            )
            beat, unit = (
                bar.findtext("attributes/time/beats"),
                bar.findtext("attributes/time/beat-type"),
            )
            if beat and unit and beat.isdigit() and unit.isdigit() and int(unit):
                meters[pi] = F(4 * int(beat), int(unit))
            es = read_bar(bar, divisions[pi], pi)
            if es and bar.get("implicit") != "yes":
                if evidence is not None:
                    from staff_evidence import printed_events

                    ready = set()
                    staves = {e.staff for e in es}
                    for si in evidence.states.get((pi, idx), ({}, {}))[0]:
                        missing_row = evidence.rows.get((pi, idx, si))
                        if missing_row and missing_row["vector"]:
                            staves.add(si)
                    for si in sorted(staves):
                        row = evidence.rows.get((pi, idx, si))
                        source = [e for e in es if e.staff == si]
                        rebuilt = (
                            printed_events(row, source, meters[pi], divisions[pi])
                            if row and meters[pi]
                            else None
                        )
                        if rebuilt:
                            found, changed = rebuilt
                            if changed:
                                es = [e for e in es if e.staff != si] + found
                                revised.add(pi)
                            else:
                                for e in source:
                                    e.physical = e.old
                            ready.add(si)
                    if evidence.enrich(pi, idx, es, divisions[pi], ready):
                        revised.add(pi)
                groups[pi] = es
        if not groups or len({meters[pi] for pi in groups}) != 1:
            continue
        meter = meters[next(iter(groups))]
        if not meter:
            continue
        common = metric_times(groups, meter)
        for pi, events in groups.items():
            times = {
                id(e): (
                    e.physical
                    if e.physical is not None
                    else common[e.column]
                    if common
                    else e.old
                )
                for e in events
            }
            if common or pi in revised:
                for ni, e in enumerate(events):
                    e.column = ni
                timeline = {e.column: times[id(e)] for e in events}
                if rewrite(
                    bars[pi][idx], events, timeline, divisions[pi], pi in revised
                ):
                    changes.append((parts[pi].get("id"), bars[pi][idx].get("number")))
    return changes
