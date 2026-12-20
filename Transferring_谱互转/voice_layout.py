"""从单行有音高谱表的量化音符区间推断声部。_Infer voices from quantized note spans on one pitched staff."""

from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from itertools import permutations


def trim_legato_tails(events, div):
    """将单线旋律中反复出现的演奏重叠保留为收音偏移。_Keep recurring overlaps in one melodic line as release offsets."""
    starts = defaultdict(list)
    for event in events:
        starts[event.start].append(event)
    times = sorted(starts)
    tails, borderline, hard = set(), set(), set()
    prior_end = 0
    for i, (a, b) in enumerate(zip(times, times[1:])):
        left, right = starts[a], starts[b]
        last = max(e.stop for e in left)
        if last > b:
            overlap = last - b
            after = times[i + 2] if i + 2 < len(times) else right[0].stop
            if (
                len(left) == len(right) == 1
                and prior_end <= b
                and last <= after
                and last < right[0].stop
                and overlap <= div // 2
                and 2 * overlap <= b - a
                and 2 * overlap <= right[0].stop - b
            ):
                if 3 * overlap <= min(b - a, right[0].stop - b):
                    tails.add(i)
                else:
                    borderline.add(i)
            else:
                hard.add(i)
        prior_end = max(prior_end, last)
    # 某些连奏音色的尾音可延续至下个短音的一半。_Some legato sounds sustain halfway into the next short note.
    # 仅在整轨都支持这种解释时才按尾音处理。_Treat these as releases only if the whole track supports it.
    if (
        not hard
        and len(tails) >= max(3, 2 * len(borderline))
        and all(len(notes) == 1 for notes in starts.values())
    ):
        tails.update(borderline)
    else:
        hard.update(borderline)
    transfers = []
    for i in sorted(tails):
        event = starts[times[i]][0]
        end = times[i + 1]
        # 独立声部附近的孤立重叠若有歧义则保留。_Keep ambiguous isolated overlaps near independent lines.
        neighbors = range(max(0, i - 3), min(len(times) - 1, i + 4))
        repeated = any(
            j != i and j in tails and abs(times[j] - times[i]) <= 8 * div
            for j in neighbors
        )
        if not any(j in hard for j in (i - 1, i + 1)) and (
            repeated or event.stop - end <= div // 8
        ):
            event.stop = end
            transfers.append((event, starts[end][0]))
    return transfers


@dataclass
class Group:
    start: int
    stop: int
    notes: list

    @property
    def center(self):
        return sum(e.position for e in self.notes) / len(self.notes)


def order_layers(groups):
    """为重叠节奏分配声部。_Assign overlapping rhythms to separate voices.
    按同时发声的音高排列上下声部。_Order voices by the pitches that sound together.
    """
    lanes = []
    above = defaultdict(int)
    for group in groups:
        pitch = group.center
        free = [i for i, lane in enumerate(lanes) if lane[-1].stop <= group.start]
        if free:
            index = min(free, key=lambda i: abs(lanes[i][-1].center - pitch))
        elif len(lanes) < 4:
            index = len(lanes)
            lanes.append([])
        else:
            # 阅读器每行谱表支持四个声部。_Readers support four voices per staff.
            # 更密集的起音并入最近音区的和弦。_Group extra attacks into chords in the nearest register.
            # 用延音线连接分段和弦，保留各音的结束时间。_Tie chord segments to preserve each note’s ending.
            index = min(range(4), key=lambda i: abs(lanes[i][-1].center - pitch))
        for i, lane in enumerate(lanes):
            if i == index or not lane:
                continue
            other = lane[-1]
            overlap = min(other.stop, group.stop) - group.start
            if overlap > 0 and pitch != other.center:
                high, low = (index, i) if pitch > other.center else (i, index)
                above[high, low] += overlap
        lanes[index].append(group)
    # 第 1 声部在上，第 2 声部在下。_Voice 1 is highest and voice 2 lowest.
    # 其他声部居中。_Place any additional voices between them.
    order = max(
        permutations(range(len(lanes))),
        key=lambda seq: sum(
            above[upper, lower] for j, upper in enumerate(seq) for lower in seq[j + 1 :]
        ),
    )
    return [lanes[i] for i in (order[0], order[-1], *order[1:-1])]


def pitched_lanes(events, div, separate=False, registers=()):
    intervals = defaultdict(list)
    for event in events:
        intervals[event.start, event.stop].append(event)
    groups = []
    for (a, b), notes in intervals.items():
        pitches = sorted({n.position for n in notes})
        if separate and len(pitches) > 1:
            cut = max(range(1, len(pitches)), key=lambda i: pitches[i] - pitches[i - 1])
            groups.append(Group(a, b, [n for n in notes if n.position < pitches[cut]]))
            notes = [n for n in notes if n.position >= pitches[cut]]
        groups.append(Group(a, b, notes))
    groups.sort(key=lambda g: (g.start, -g.center, -g.stop))
    components = []
    extent = -1
    for group in groups:
        if group.start >= extent:
            components.append([])
        components[-1].append(group)
        extent = max(extent, group.stop)
    # 重叠的时值可关联不同节奏。_Overlapping spans link independent rhythms.
    # 起止相同的音保留为和弦。_Keep notes with matching endpoints in a chord.
    # 若相邻独立声部明确划分音区则拆开。_Split when adjacent voices establish separate registers.
    layers = {
        i: order_layers(group) for i, group in enumerate(components) if len(group) > 1
    }
    if not layers and not registers:
        return [events]
    anchors = sorted(layers)
    transfer_times = [t for t, _, _ in registers]
    result = [[] for _ in range(max(map(len, layers.values()), default=2))]
    for i, component in enumerate(components):
        if i in layers:
            for lane, groups in enumerate(layers[i]):
                for g in groups:
                    result[lane].extend(g.notes)
            continue
        group = component[0]
        j = bisect_left(anchors, i)
        nearby = []
        for index in anchors[max(0, j - 1) : j + 1]:
            lines = layers[index]
            if len(lines) != 2:
                continue
            edge = -1 if index < i else 0
            upper, lower = (line[edge] for line in lines)
            gap = (
                group.start - max(upper.stop, lower.stop)
                if index < i
                else min(upper.start, lower.start) - group.stop
            )
            if gap <= 4 * div and upper.center > lower.center:
                nearby.append((gap, upper.center, lower.center))
        if not nearby and registers:
            j = bisect_left(transfer_times, group.start)
            nearby = [
                (abs(t - group.start), high, low)
                for t, high, low in registers[max(0, j - 1) : j + 1]
                if abs(t - group.start) <= 8 * div
            ]
        if not nearby:
            result[0].extend(group.notes)
            continue
        _, high, low = min(nearby)
        for event in group.notes:
            lane = int(abs(event.position - low) < abs(event.position - high))
            result[lane].append(event)
    return result
