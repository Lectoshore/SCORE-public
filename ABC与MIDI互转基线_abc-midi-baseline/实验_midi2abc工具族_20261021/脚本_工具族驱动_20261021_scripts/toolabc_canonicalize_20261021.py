"""把 midi2abc 的分声部输出整理为按小节交错的 ABC，并导出声部与 MIDI 通道映射。

正文一行一个小节，以 [V:N] 标记声部。L:1/16 是基本时值，短音仍可写成分数。
普通输出不携带 MIDI 的完整力度、踏板和速度曲线。
"""

import argparse
import json
import os
import re
from pathlib import Path

GM_NAMES = [
    "Acoustic Grand Piano",
    "Bright Acoustic Piano",
    "Electric Grand Piano",
    "Honky-tonk Piano",
    "Electric Piano 1",
    "Electric Piano 2",
    "Harpsichord",
    "Clavinet",
    "Celesta",
    "Glockenspiel",
    "Music Box",
    "Vibraphone",
    "Marimba",
    "Xylophone",
    "Tubular Bells",
    "Dulcimer",
    "Drawbar Organ",
    "Percussive Organ",
    "Rock Organ",
    "Church Organ",
    "Reed Organ",
    "Accordion",
    "Harmonica",
    "Tango Accordion",
    "Acoustic Guitar nylon",
    "Acoustic Guitar steel",
    "Electric Guitar jazz",
    "Electric Guitar clean",
    "Electric Guitar muted",
    "Overdriven Guitar",
    "Distortion Guitar",
    "Guitar harmonics",
    "Acoustic Bass",
    "Electric Bass finger",
    "Electric Bass pick",
    "Fretless Bass",
    "Slap Bass 1",
    "Slap Bass 2",
    "Synth Bass 1",
    "Synth Bass 2",
    "Violin",
    "Viola",
    "Cello",
    "Contrabass",
    "Tremolo Strings",
    "Pizzicato Strings",
    "Orchestral Harp",
    "Timpani",
    "String Ensemble 1",
    "String Ensemble 2",
    "Synth Strings 1",
    "Synth Strings 2",
    "Choir Aahs",
    "Voice Oohs",
    "Synth Voice",
    "Orchestra Hit",
    "Trumpet",
    "Trombone",
    "Tuba",
    "Muted Trumpet",
    "French Horn",
    "Brass Section",
    "Synth Brass 1",
    "Synth Brass 2",
    "Soprano Sax",
    "Alto Sax",
    "Tenor Sax",
    "Baritone Sax",
    "Oboe",
    "English Horn",
    "Bassoon",
    "Clarinet",
    "Piccolo",
    "Flute",
    "Recorder",
    "Pan Flute",
    "Blown Bottle",
    "Shakuhachi",
    "Whistle",
    "Ocarina",
    "Lead 1 square",
    "Lead 2 sawtooth",
    "Lead 3 calliope",
    "Lead 4 chiff",
    "Lead 5 charang",
    "Lead 6 voice",
    "Lead 7 fifths",
    "Lead 8 bass",
    "Pad 1 new age",
    "Pad 2 warm",
    "Pad 3 polysynth",
    "Pad 4 choir",
    "Pad 5 bowed",
    "Pad 6 metallic",
    "Pad 7 halo",
    "Pad 8 sweep",
    "FX 1 rain",
    "FX 2 soundtrack",
    "FX 3 crystal",
    "FX 4 atmosphere",
    "FX 5 brightness",
    "FX 6 goblins",
    "FX 7 echoes",
    "FX 8 sci-fi",
    "Sitar",
    "Banjo",
    "Shamisen",
    "Koto",
    "Kalimba",
    "Bag pipe",
    "Fiddle",
    "Shanai",
    "Tinkle Bell",
    "Agogo",
    "Steel Drums",
    "Woodblock",
    "Taiko Drum",
    "Melodic Tom",
    "Synth Drum",
    "Reverse Cymbal",
    "Guitar Fret Noise",
    "Breath Noise",
    "Seashore",
    "Bird Tweet",
    "Telephone Ring",
    "Helicopter",
    "Applause",
    "Gunshot",
]
assert len(GM_NAMES) == 128


def scan_source(src_mid):
    """按音轨序号、通道号排列有起音的声部，记录音色、音符数和累计音高。"""
    import mido

    mid = mido.MidiFile(src_mid)
    pairs = {}  # (track,ch) -> dict(prog, notes, pitch_sum, first_tick)
    for ti, tr in enumerate(mid.tracks):
        t = 0
        loc = {}
        for m in tr:
            t += m.time
            if m.type == "note_on" and m.velocity > 0:
                d = loc.setdefault(
                    m.channel, dict(prog=0, notes=0, pitch_sum=0, first_tick=t)
                )
                d["notes"] += 1
                d["pitch_sum"] += m.note
            elif m.type == "program_change":
                d = loc.setdefault(
                    m.channel, dict(prog=0, notes=0, pitch_sum=0, first_tick=None)
                )
                if "prog_set" not in d:
                    d["prog"] = m.program
                    d["prog_set"] = True
        for ch, d in loc.items():
            if d["notes"] > 0:  # 只有 program_change 没音符的通道不成声部
                pairs[(ti, ch)] = d
    order = sorted(pairs)
    return mid, pairs, order


def clef_of(ch, mean_pitch):
    if ch == 9:
        return "perc"
    return "bass" if mean_pitch < 60 else "treble"


def bar_units(meter):
    num, den = meter.split("/")
    return int(num) * 16 // int(den)


KEY_FLATS = {"F": 1, "Bb": 2, "Eb": 3, "Ab": 4, "Db": 5, "Gb": 6, "Cb": 7}
KEY_SHARPS = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7}
FLAT_ORDER = "BEADGCF"
SHARP_ORDER = "FCGDAEB"


def key_altered_letters(key):
    """返回受调号影响的音名字母和变音方向。"""
    k = key.strip()
    if k in KEY_FLATS:
        n = KEY_FLATS[k]
        return set(FLAT_ORDER[:n]), "flat"
    if k in KEY_SHARPS:
        n = KEY_SHARPS[k]
        return set(SHARP_ORDER[:n]) if n else set(), "sharp"
    raise SystemExit(f"未知调号 {key}，无法确定打击乐声部的变音记号。")


TOK_RE = re.compile(r"([\^_=]*)([A-Ga-g])([,\'\d/]*)")


def absolutize_accidentals(bar_str, altered, kind):
    """打击乐声部用 K:none，原来的调号须展开成显式升降记号。

    只在同一小节内沿用先前出现的显式记号，跨小节重新判断。
    """
    fix = "_" if kind == "flat" else "^"
    state = {}
    out = []
    for m in TOK_RE.finditer(bar_str):
        acc, letter, tail = m.groups()
        L = letter.upper()
        if acc:
            state[L] = acc
            continue  # 原样保留, 位置不挪
        if L in state:
            continue  # 继承本小节显式记号
        if L in altered:
            out.append((m.start(1), fix))
    if not out:
        return bar_str
    res = bar_str
    for st, fx in sorted(out, reverse=True):
        res = res[:st] + fx + res[st:]
    return res


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("raw_abc", "src_mid", "out_abc", "out_map"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    src_mid, out_abc, out_map = args.src_mid, args.out_abc, args.out_map
    if out_abc.resolve() == out_map.resolve() or any(
        os.path.lexists(path) for path in (out_abc, out_map)
    ):
        parser.error("请提供两个尚未使用的独立输出路径。")
    raw = args.raw_abc.read_text(encoding="utf-8", errors="replace").splitlines()

    # ---- 解析 raw 头 ----
    meter, qline, key = None, None, "C"
    voices = []  # 依 raw 出现序: dict(v=N, program=None)
    rawbody = {}  # v -> [体行(未拼)]
    bodies = {}  # v -> [小节内容(无小节线)]
    cur = None
    for ln in raw:
        ls = ln.strip()
        if ls.startswith("M:"):
            meter = ls.split()[1]
        elif ls.startswith("L:"):
            assert ls.replace("L: ", "L:").split(":")[1].strip() == "1/16", (
                f"非预期 L: {ls}(-aul 16 失效?)"
            )
        elif ls.startswith("Q:"):
            qline = ls.replace(" ", "")
        elif ls.startswith("K:"):
            key = ls.split()[0][2:]
        elif ls.startswith("V:"):
            cur = int(ls.split()[0][2:])
            voices.append(dict(v=cur, program=None))
            rawbody[cur] = []
        elif ls.startswith("%%MIDI program") and cur is not None:
            voices[-1]["program"] = int(ls.split()[-1])
        elif ls.startswith(("%", "X:", "T:", "%%")):
            continue
        elif ls and cur is not None:
            assert not ls.endswith("\\"), f"非预期续行: {ls[:60]}"
            rawbody[cur].append(ls)
    assert meter and qline and voices, "raw 头解析不完整"
    # 行宽超限时 midi2abc 无标记硬换行(-bps 1 只加小节断行): 逐声部拼接到小节线为止;
    # 声部末小节可能缺小节线，在最后补齐。
    for v_, lines in rawbody.items():
        pend = ""
        bars = []
        for ls in lines:
            pend = (pend + " " + ls).strip()
            if pend.endswith("|"):
                bars.extend(b for b in pend.split("|") if b.strip())
                pend = ""
        if pend:
            bars.extend(b for b in (pend + "|").split("|") if b.strip())
        assert all(bars), f"V{v_} 空小节内容"
        bodies[v_] = bars

    # ---- 源映射 (轨,通道) 对序 == V 序 ----
    mid, pairs, order = scan_source(src_mid)
    assert len(order) == len(voices), (
        f"voice 数不匹配: raw={len(voices)} 源(轨,通道)对={len(order)}，无法确定各声部所属的音轨和通道。"
    )
    vmap = {}
    prog_diffs = []
    for i, v_ in enumerate(voices):
        tk, ch = order[i]
        d = pairs[(tk, ch)]
        mean_p = d["pitch_sum"] / d["notes"] if d["notes"] else 60
        # program 单源=工具自身 raw %%MIDI program(工具视角); 源首个 program_change 仅作交叉核对
        prog = v_["program"] if v_["program"] is not None else d["prog"]
        if v_["program"] is not None and v_["program"] != d["prog"]:
            prog_diffs.append(dict(v=v_["v"], raw=v_["program"], src=d["prog"]))
        vmap[v_["v"]] = dict(
            track=tk,
            channel=ch,
            program=prog,
            src_notes=d["notes"],
            clef=clef_of(ch, mean_p),
            nm="Drums" if ch == 9 else GM_NAMES[prog],
        )

    # ---- 体行小节数与补齐 ----
    nbars = {v: len(bodies[v]) for v in bodies}
    nmax = max(nbars.values())
    padded = {v: nmax - nbars[v] for v in nbars}
    if any(padded.values()):
        full = bar_units(meter)
        for v, p in padded.items():
            bodies[v].extend(["z" + str(full)] * p)
    # 取消打击乐声部调号时，保留原变音，避免 MIDI 鼓件编号随之改变。
    altered, kind = key_altered_letters(key)
    n_naturals = 0
    for v, m in vmap.items():
        if m["clef"] == "perc":
            new = [absolutize_accidentals(b, altered, kind) for b in bodies[v]]
            n_naturals += sum(1 for a, b in zip(bodies[v], new) if a != b)
            bodies[v] = new

    # ---- 组装正典 ----
    out = ["%Pop %None %None %None", f"M:{meter}", "L:1/16", qline, f"K:{key}"]
    for v_ in voices:
        v = v_["v"]
        m = vmap[v]
        out.append(f'V:{v} {m["clef"]} nm="{m["nm"]}"')
        if m["clef"] == "perc":
            out.append("K:none")
    for b in range(nmax):
        seg = "".join(f"[V:{v_['v']}]{bodies[v_['v']][b]}|" for v_ in voices)
        out.append(seg)
    with out_abc.open("x", encoding="utf-8") as stream:
        stream.write("\n".join(out) + "\n")
    mapping = dict(
        meter=meter,
        qline=qline,
        key=key,
        n_bars=nmax,
        padded_bars=padded,
        prog_diffs=prog_diffs,
        n_naturalized_bars=n_naturals,
        voices=vmap,
    )
    with out_map.open("x", encoding="utf-8") as stream:
        json.dump(mapping, stream, ensure_ascii=False, indent=1)
    print(
        f"正典化 OK: {os.path.basename(out_abc)} V数={len(voices)} 小节={nmax} "
        f"补齐={ {k: v for k, v in padded.items() if v} or '无' } "
        f"perc还原号行={n_naturals}"
    )


if __name__ == "__main__":
    main()
