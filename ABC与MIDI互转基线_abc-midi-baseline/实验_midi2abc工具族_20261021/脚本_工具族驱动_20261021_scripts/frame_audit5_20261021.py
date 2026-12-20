"""核对指定拍位区间的音高与起音，并检查整曲的声部格式和通道音符数。"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import mido


def parse_notes(path):
    mid = mido.MidiFile(path)
    notes = []
    for tr in mid.tracks:
        t = 0
        active = {}
        for m in tr:
            t += m.time
            if m.type == "note_on" and m.velocity > 0:
                active.setdefault((m.channel, m.note), []).append(t)
            elif m.type == "note_off" or (m.type == "note_on" and m.velocity == 0):
                k = (m.channel, m.note)
                if active.get(k):
                    on = active[k].pop(0)
                    notes.append(
                        dict(ch=m.channel, pitch=m.note, on=on, dur=max(1, t - on))
                    )
    return notes, mid.ticks_per_beat


def parse_canonical_canonical(path):
    """头要素 + 每行小节结构断言"""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    a = {}
    assert lines[0].startswith("%Pop %"), "行1 %Pop 头缺失"
    body_start = 0
    perc_pending = False
    n_vdef = 0
    for i, ln in enumerate(lines):
        if ln.startswith("M:"):
            assert " " not in ln, f"M: 带空格: {ln}"
            a["M"] = ln[2:]
        elif ln.startswith("L:"):
            assert ln == "L:1/16", f"L 非 1/16: {ln}"
        elif ln.startswith("Q:1/4="):
            a["Q"] = ln
        elif ln.startswith("K:") and "V:" not in ln and body_start == 0 and n_vdef == 0:
            assert "%" not in ln, f"K 带注释: {ln}"
            a["K"] = ln[2:]
        elif ln.startswith("V:") and " nm=" in ln:
            n_vdef += 1
            assert re.match(r'V:\d+ (treble|bass|perc) nm="[^"]+"$', ln), (
                f"V 行不合式: {ln}"
            )
            perc_pending = ln.split()[1] == "perc"
        elif ln.startswith("K:none") and perc_pending:
            perc_pending = False
        elif ln.startswith(("X:", "T:", "%%", "%***")):
            raise AssertionError(f"正典件含禁行: {ln[:50]}")
    body_start = next(i for i, ln in enumerate(lines) if ln.startswith("[V:"))
    body = lines[body_start:]
    assert perc_pending is False, "perc 声部后缺 K:none"
    nvoices = n_vdef
    for ln in body:
        assert ln.startswith("[V:1]"), f"体行不以 [V:1] 开头: {ln[:40]}"
        segs = re.findall(r"\[V:(\d+)\]([^|]*)\|", ln)
        assert len(segs) == nvoices, f"体行声部段数 {len(segs)} != 声部数 {nvoices}"
        assert [int(v) for v, _ in segs] == list(range(1, nvoices + 1)), (
            f"声部序乱: {ln[:60]}"
        )
    a["n_voices"] = n_vdef
    a["n_bars"] = len(body)
    return a, body


def abc_note_to_midi(letter, acc, commas, apostrophes, key_map):
    base = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[letter.upper()]
    octave = 4 - len(commas) + len(apostrophes)
    if letter.islower():
        base_shift = 12  # 小写 = 中音区上一组
    else:
        base_shift = 0
    n = (octave + 1) * 12 + base + base_shift
    if acc == "^":
        n += 1
    elif acc == "_":
        n -= 1
    elif acc == "=":
        pass
    else:
        n += key_map.get(letter.upper(), 0)
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("需要开启 Python 断言以检查 ABC 格式。")
    winlist = json.loads(args.manifest.read_text(encoding="utf-8"))
    if not isinstance(winlist, list) or not winlist:
        parser.error("请提供非空的窗口清单。")
    out = []
    for w in winlist:
        tag = w["tag"]
        src, src_tpq = parse_notes(w["src"])
        ren, ren_tpq = parse_notes(w["rendered"])
        a, body = parse_canonical_canonical(w["canonical"])
        # 两个文件可能使用不同 PPQN。先按各自的四分音符单位选窗，
        # 再把源文件的起音换算到渲染文件的 tick 坐标，右端点不计入。
        lo, hi = w["bar_lo"], w["bar_hi"]
        if not 0 <= lo < hi:
            parser.error("检查窗口需要满足 0 ≤ 起拍 < 结束拍。")
        tol = max(1, ren_tpq // 8)
        s_win = [n for n in src if lo <= n["on"] / src_tpq < hi]
        s_scaled = [dict(n, on_r=int(n["on"] * ren_tpq / src_tpq)) for n in s_win]
        r_win = [n for n in ren if lo <= n["on"] / ren_tpq < hi]
        pool = sorted(
            range(len(r_win)), key=lambda i: (r_win[i]["on"], r_win[i]["pitch"])
        )
        used = set()
        miss = []
        hit = 0
        for sn in sorted(s_scaled, key=lambda x: (x["on_r"], x["pitch"])):
            best = None
            for i in pool:
                if i in used:
                    continue
                rn = r_win[i]
                if rn["pitch"] != sn["pitch"]:
                    continue
                if abs(rn["on"] - sn["on_r"]) <= tol:
                    best = i
                    break
            if best is None:
                miss.append(
                    dict(
                        on=round(sn["on_r"] / ren_tpq, 3),
                        pitch=sn["pitch"],
                        ch=sn["ch"],
                    )
                )
            else:
                used.add(best)
                hit += 1
        extra = [
            dict(
                on=round(r_win[i]["on"] / ren_tpq, 3),
                pitch=r_win[i]["pitch"],
                ch=r_win[i]["ch"],
            )
            for i in range(len(r_win))
            if i not in used
        ]
        # 逐通道音符数(全曲, 非窗): 渲染 vs 源
        cs = Counter(n["ch"] for n in src)
        cr = Counter(n["ch"] for n in ren)
        res = dict(
            tag=tag,
            window_range=[w["bar_lo"], w["bar_hi"]],
            fmt=dict(
                M=a.get("M"),
                Q=a.get("Q"),
                K=a.get("K"),
                n_voices=a["n_voices"],
                n_bars=a["n_bars"],
            ),
            window=dict(
                src_notes=len(s_win), hit=hit, miss=miss[:10], extra=extra[:10]
            ),
            channel_counts=dict(
                src=dict(cs), rendered=dict(cr), equal=dict(cs) == dict(cr)
            ),
        )
        out.append(res)
        print(
            f"{tag}: 窗内 源{len(s_win)} 命中{hit} 漏{len(miss)} 多{len(extra)} | "
            f"全曲通道数相等={dict(cs) == dict(cr)} | 头 M={a.get('M')} K={a.get('K')}"
        )
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(out, stream, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
