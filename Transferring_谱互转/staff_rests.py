"""演奏用谱简化收音后不足十六分音符的空隙。_Simplify release gaps shorter than a sixteenth in the player’s score."""

from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
from xml.etree.ElementTree import Element

from exchange import TYPES, get_pitch, reset_length_notation, written_length
from masters import notation_ties

GRID = F(1, 4)  # 以四分音符为单位的十六分音符。_One sixteenth in quarter-note units.
VALUES = sorted({F(v) * d for v in TYPES.values() for d in (1, F(3, 2))}, reverse=True)
FLAGS = {
    name: i
    for i, name in enumerate(
        ("eighth", "16th", "32nd", "64th", "128th", "256th", "512th", "1024th"), 1
    )
}
PLAIN = {
    "pitch",
    "unpitched",
    "rest",
    "instrument",
    "chord",
    "duration",
    "tie",
    "voice",
    "type",
    "dot",
    "accidental",
    "stem",
    "notehead",
    "staff",
    "beam",
    "notations",
}


def lane(n):
    return n.findtext("staff", "1"), n.findtext("voice", "1")


def tied(n, kind):
    return n.find(f"tie[@type='{kind}']") is not None


def short_rest(n):
    return (
        n.tag == "note"
        and n.find("rest") is not None
        and FLAGS.get(n.findtext("type"), 0) >= 3
    )


def ordinary(n, div):
    if (
        n.tag != "note"
        or n.find("duration") is None
        or set(n.attrib) - {"attack", "release"}
    ):
        return False
    if any(c.tag not in PLAIN for c in n) or any(
        c.tag != "tied" or set(c.attrib) - {"type"} for c in n.findall("notations/*")
    ):
        return False
    rest = n.find("rest")
    if rest is not None and (rest.attrib or len(rest) or n.attrib):
        return False
    return written_length(n) == F(int(n.findtext("duration")), div)


@dataclass
class Span:
    start: F
    end: F
    groups: list
    rest: bool

    def __post_init__(self):
        self.original_start = self.start
        self.original_end = self.end

    def joins(self, group):
        if self.rest:
            return group[0].find("rest") is not None
        previous = self.groups[-1]
        return len(group) == len(previous) and all(
            tied(a, "start")
            and tied(b, "stop")
            and get_pitch(a) == get_pitch(b)
            and [i.attrib for i in a.findall("instrument")]
            == [i.attrib for i in b.findall("instrument")]
            for a, b in zip(previous, group)
        )


def spelling(start, end, beat, rest=False):
    """从弱位开始跨拍时在拍点拆分。_Split offbeat spans at the next beat.
    休止符拆分后的时值不得小于网格单位。_Never split a rest into values smaller than the grid.
    """
    pieces = []
    while start < end:
        remaining = end - start
        limit = remaining
        if start % beat:
            limit = min(limit, beat - start % beat)
        elif remaining > beat and remaining % beat:
            limit = remaining // beat * beat
        if rest and limit % GRID:
            limit = (
                remaining  # 起音偏离网格也可用简单休止符。_An off-grid entry may still allow a simple rest.
            )
        value = next(
            (v for v in VALUES if v <= limit and (not rest or v >= GRID)), None
        )
        if value is None:
            return None
        pieces.append(value)
        start += value
    return pieces


def choose_boundary(spans, i, beat, div):
    gap = spans[i]
    length = gap.end - gap.start
    lower = length // GRID * GRID
    if lower == length:
        return gap.start, gap.end
    best = None
    for new_length in (lower, lower + GRID):
        delta = length - new_length
        for left, idx in ((True, i - 1), (False, i + 1)):
            if not 0 <= idx < len(spans):
                continue
            note = spans[idx]
            endpoint = note.groups[-1] if left else note.groups[0]
            if any(tied(n, "start" if left else "stop") for n in endpoint):
                continue
            start, end = (
                (note.start, note.end + delta)
                if left
                else (note.start - delta, note.end)
            )
            if end <= start:
                continue
            new_start, new_end = (
                (gap.start + delta, gap.end) if left else (gap.start, gap.end - delta)
            )
            notes = spelling(start, end, beat)
            rests = spelling(new_start, new_end, beat, True)
            if (
                notes is None
                or rests is None
                or any((d * div).denominator != 1 for d in notes + rests)
            ):
                continue
            # 优先少用延音线、用常见时值并保留起音。_Prefer fewer ties, common values and unchanged onsets.
            # 若后音能容纳调整量，就保留开头的休止符。_Keep an initial rest if the next note can absorb the change.
            score = (
                (len(notes) - len(note.groups)) * 3
                + len(rests) * 2
                + sum(4 for d in notes if d < GRID)
            )
            score += sum(1 for d in notes + rests if d.numerator % 3 == 0)
            score += 2 * int(not left)
            if i == 0 and not rests:
                score += 5
            candidate = (score, not left, new_start, new_end)
            if best is None or candidate < best:
                best = candidate
    return None if best is None else best[2:]


def write_span(span, beat, div, origins=None):
    lengths = spelling(span.start, span.end, beat, span.rest)
    groups = []
    for i, length in enumerate(lengths):
        group = deepcopy(span.groups[0])
        for j, n in enumerate(group):
            first, last = span.groups[0][j], span.groups[-1][j]
            if origins is not None:
                origins[n] = [item for original in span.groups for item in origins[original[j]]]
            n.find("duration").text = str(int(length * div))
            reset_length_notation(n, length)
            if span.rest:
                continue
            notation_ties(
                n,
                i + 1 < len(lengths) or tied(last, "start"),
                i > 0 or tied(first, "stop"),
            )
            if i and n.find("accidental") is not None:
                n.remove(n.find("accidental"))
            for key, val, keep in (
                (
                    "attack",
                    F(first.get("attack", "0"))
                    + (span.original_start - span.start) * div,
                    i == 0,
                ),
                (
                    "release",
                    F(last.get("release", "0")) + (span.original_end - span.end) * div,
                    i + 1 == len(lengths),
                ),
            ):
                n.attrib.pop(key, None)
                if keep and val:
                    # MusicXML 偏移量可带小数。_MusicXML offsets may be fractional.
                    # 此处的调整量须为整数个时值单位。_Apply the change in whole ticks.
                    n.set(
                        key,
                        format(Decimal(val.numerator) / Decimal(val.denominator), "f"),
                    )
        groups.append(group)
    return groups


def rebeam(groups, start, beat, div):
    runs = []
    prior = None
    for group in groups:
        for n in group:
            for b in n.findall("beam"):
                n.remove(b)
        n = group[0]
        flags = FLAGS.get(n.findtext("type"), 0) if n.find("rest") is None else 0
        pulse = start // beat
        if flags:
            if prior != pulse:
                runs.append([])
            runs[-1].append((n, flags))
        prior = pulse if flags else None
        start += F(int(n.findtext("duration")), div)
    for run in runs:
        if len(run) < 2:
            continue
        for i, (n, flags) in enumerate(run):
            at = next(
                (
                    j
                    for j, c in enumerate(n)
                    if c.tag in {"notations", "lyric", "play", "listen"}
                ),
                len(n),
            )
            for level in range(1, flags + 1):
                before = i > 0 and run[i - 1][1] >= level
                after = i + 1 < len(run) and run[i + 1][1] >= level
                if before and after:
                    kind = "continue"
                elif before:
                    kind = "end"
                elif after:
                    kind = "begin"
                else:
                    kind = "backward hook" if i else "forward hook"
                beam = Element("beam", number=str(level))
                beam.text = kind
                n.insert(at + level - 1, beam)


def rewrite_run(groups, start, beat, div, bar_number, changes, origins=None):
    if not any(short_rest(g[0]) for g in groups):
        return [n for g in groups for n in g]
    spans = []
    cursor = start
    for group in groups:
        end = cursor + F(int(group[0].findtext("duration")), div)
        if spans and spans[-1].joins(group):
            spans[-1].end = spans[-1].original_end = end
            spans[-1].groups.append(group)
        else:
            spans.append(Span(cursor, end, [group], group[0].find("rest") is not None))
        cursor = end
    changed = set()
    for i, gap in enumerate(spans):
        if not gap.rest or not any(short_rest(g[0]) for g in gap.groups):
            continue
        choice = choose_boundary(spans, i, beat, div)
        if choice is None:
            continue
        a, b = choice
        if a != gap.start:
            spans[i - 1].end = a
            changed.add(i - 1)
        if b != gap.end:
            spans[i + 1].start = b
            changed.add(i + 1)
        gap.start, gap.end = a, b
        changed.add(i)
        changes.append(
            {
                "bar": bar_number,
                "staff": lane(gap.groups[0][0])[0],
                "voice": lane(gap.groups[0][0])[1],
                "old_rest": [str(gap.original_start), str(gap.original_end)],
                "written_rest": [str(a), str(b)],
                "short_symbols": sum(short_rest(g[0]) for g in gap.groups),
            }
        )
    if not changed:
        return [n for g in groups for n in g]
    out = []
    for i, span in enumerate(spans):
        out.extend(write_span(span, beat, div, origins) if i in changed else span.groups)
    rebeam(out, start, beat, div)
    return [n for g in out for n in g]


def simplify_bar(bar, div, meter, origins=None):
    """只处理同一声部的连续音符。_Process consecutive notes within one voice.
    遇到时间定位或记谱标记时分段。_Split at timing and notation marks.
    """
    if not any(short_rest(n) for n in bar):
        return []
    children = list(bar)
    out = []
    changes = []
    run = []
    cursor = onset = F()

    def pulse():
        beats, unit = meter
        return F(4, unit) * (3 if beats > 3 and beats % 3 == 0 else 1)

    def flush():
        nonlocal run
        if run:
            out.extend(
                rewrite_run(run, onset, pulse(), div, bar.get("number"), changes, origins)
            )
            run = []

    i = 0
    while i < len(children):
        n = children[i]
        i += 1
        if n.tag != "note":
            flush()
            out.append(n)
            if n.tag in {"forward", "backup"}:
                cursor += F(int(n.findtext("duration")), div) * (
                    1 if n.tag == "forward" else -1
                )
            if n.tag == "attributes":
                div = int(n.findtext("divisions", str(div)))
                if n.find("time/beats") is not None:
                    meter = (
                        int(n.findtext("time/beats")),
                        int(n.findtext("time/beat-type")),
                    )
            continue
        group = [n]
        while (
            i < len(children)
            and children[i].tag == "note"
            and children[i].find("chord") is not None
        ):
            group.append(children[i])
            i += 1
        d = F(int(n.findtext("duration", "0")), div)
        if run and lane(n) != lane(run[-1][0]):
            flush()
        if n.find("chord") is not None or any(
            not ordinary(c, div)
            or lane(c) != lane(n)
            or c.findtext("duration") != n.findtext("duration")
            for c in group
        ):
            flush()
            out.extend(group)
        else:
            if not run:
                onset = cursor
            run.append(group)
        if n.find("chord") is None:
            cursor += d
    flush()
    if changes:
        bar[:] = out
    return changes
