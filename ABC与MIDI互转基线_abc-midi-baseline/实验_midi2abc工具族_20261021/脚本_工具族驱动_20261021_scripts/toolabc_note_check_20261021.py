"""在拍位坐标内比较原始 MIDI 和往返 MIDI。保留严格与宽松两档读数。"""

import argparse
import json
import os
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import mido

BEAT_STRICT = 0.12  # 严格匹配窗 0.12 拍（120 BPM 时约 60 毫秒）
BEAT_LOOSE = 0.75  # 宽松窗 0.75 拍（抓结构性平移）
DUR_BEAT_TH = 0.125  # 时值偏差阈值 1/8 拍


def parse_midi(path):
    """按时间归并轨道并配对起止事件，保留 tick 与秒两套读数。"""
    mid = mido.MidiFile(path)
    notes = []
    programs = {}
    tempo_events = []
    abs_tick = 0
    for msg in mido.merge_tracks(mid.tracks):
        abs_tick += msg.time
        if msg.type == "set_tempo":
            tempo_events.append((abs_tick, msg.tempo))
    if not tempo_events:
        tempo_events = [(0, 500000)]

    def tick2sec(tick):
        t = 0.0
        cur = 500000
        last = 0
        for tt, tempo in tempo_events:
            if tt > tick:
                break
            t += (tt - last) * cur / 1e6 / mid.ticks_per_beat
            last = tt
            cur = tempo
        return t + (tick - last) * cur / 1e6 / mid.ticks_per_beat

    active = defaultdict(list)
    abs_tick = 0
    for msg in mido.merge_tracks(mid.tracks):
        abs_tick += msg.time
        if msg.type == "program_change":
            programs.setdefault(msg.channel, msg.program)
        elif msg.type == "note_on" and msg.velocity > 0:
            active[(msg.channel, msg.note)].append((abs_tick, msg.velocity))
        elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
            k = (msg.channel, msg.note)
            if active[k]:
                on_tick, vel = active[k].pop(0)
                dur_tick = abs_tick - on_tick
                if dur_tick <= 0:
                    dur_tick = 1
                notes.append(
                    dict(
                        onset_tick=on_tick,
                        dur_tick=dur_tick,
                        onset=round(tick2sec(on_tick), 4),
                        dur=round(tick2sec(abs_tick) - tick2sec(on_tick), 4),
                        pitch=msg.note,
                        ch=msg.channel,
                        vel=vel,
                    )
                )
    for (ch, p), lst in active.items():
        for on_tick, vel in lst:
            notes.append(
                dict(
                    onset_tick=on_tick,
                    dur_tick=1,
                    onset=round(tick2sec(on_tick), 4),
                    dur=0.05,
                    pitch=p,
                    ch=ch,
                    vel=vel,
                    truncated=True,
                )
            )
    notes.sort(key=lambda n: (n["onset_tick"], n["pitch"]))
    return (
        notes,
        programs,
        dict(
            tpq=mid.ticks_per_beat,
            tempos=tempo_events[:12],
            ntracks=len(mid.tracks),
            fmt=mid.type,
        ),
    )


def beats(n, tpq):
    return n["onset_tick"] / tpq


def dbeats(n, tpq):
    return n["dur_tick"] / tpq


def greedy(orig, ours, okey, ukey, win):
    pool = list(range(len(ours)))
    matches = []
    for oi, o in enumerate(orig):
        best = None
        bestd = None
        for ui in pool:
            if ours[ui]["pitch"] != o["pitch"]:
                continue
            d = ukey(ours[ui]) - okey(o)
            if abs(d) <= win:
                if best is None or abs(d) < abs(bestd):
                    best = ui
                    bestd = d
        if best is not None:
            pool.remove(best)
            matches.append((oi, best, bestd))
    mo = set(m[0] for m in matches)
    mu = set(m[1] for m in matches)
    return (
        matches,
        [i for i in range(len(orig)) if i not in mo],
        [i for i in range(len(ours)) if i not in mu],
    )


def compare_files(orig_path, ours_path, out_json, report_path=None, *, song_name=None):
    """直接传入两份文件或由旧目录入口调用，两种入口共用同一套匹配算法。"""
    orig_path, ours_path = os.fspath(orig_path), os.fspath(ours_path)
    song_name = song_name or Path(orig_path).name
    for output in (out_json, report_path):
        if output and os.path.lexists(output):
            raise FileExistsError(f"输出已存在，请换一个文件名。{output}")
    if report_path and Path(report_path).resolve() == Path(out_json).resolve():
        raise ValueError("详细报告与 JSON 需要不同的输出路径。")
    orig, prog_o, meta_o = parse_midi(orig_path)
    ours, prog_u, meta_u = parse_midi(ours_path)
    if not orig or not ours:
        raise ValueError("两份 MIDI 都须含有起音。")
    tpq_o, tpq_u = meta_o["tpq"], meta_u["tpq"]
    tempos_us = [t for _, t in meta_o["tempos"]]
    base_tempo = (
        sorted(tempos_us)[len(tempos_us) // 2] if tempos_us else 500000
    )  # 中位速度更稳
    bpm = 60000000 / base_tempo
    tot_bo = max(beats(n, tpq_o) for n in orig)
    tot_bu = max(beats(n, tpq_u) for n in ours)

    # 先找严格窗口下匹配数最多的整体移调，再将仍未配对的起音送入宽松窗口。
    # 即使匹配率为 100%，只要 dp 非零，也应回看实际音高是否发生整体偏移。
    dp_scores = {}
    for dp in range(-12, 13):
        ours_t = [dict(u, pitch=u["pitch"] - dp) for u in ours]
        m, _, _ = greedy(
            orig,
            ours_t,
            lambda n: beats(n, tpq_o),
            lambda n: beats(n, tpq_u),
            BEAT_STRICT,
        )
        dp_scores[dp] = len(m)
    dp = max(dp_scores, key=dp_scores.get)
    ours_t = [dict(u, pitch=u["pitch"] - dp) for u in ours]

    # 两份 MIDI 的每拍刻度可能不同，先分别归一化到四分音符再配对。
    def ob(n):
        return beats(n, tpq_o)

    def ub(n):
        return beats(n, tpq_u)

    m1, uo, uu = greedy(orig, ours_t, ob, ub, BEAT_STRICT)
    m2, uo2, uu2 = greedy(
        [orig[i] for i in uo], [ours_t[i] for i in uu], ob, ub, BEAT_LOOSE
    )
    m2g = [(uo[a], uu[b], d) for a, b, d in m2]
    matches = m1 + m2g
    del_o = [orig[uo[i]] for i in uo2]
    add_u = [ours[uu[i]] for i in uu2]

    ms_per_beat = 60000 / bpm  # 以抽取到的中位速度估算毫秒值，匹配本身只用拍位。
    cat1, cat2 = [], []
    ch_map = defaultdict(lambda: defaultdict(int))
    for oi, ui, _ in matches:
        ch_map[orig[oi]["ch"]][ours[ui]["ch"]] += 1
    dom = {oc: max(uc.items(), key=lambda kv: kv[1])[0] for oc, uc in ch_map.items()}
    for oi, ui, db in matches:
        o, u = orig[oi], ours_t[ui]
        ddb = dbeats(u, tpq_u) - dbeats(o, tpq_o)
        if abs(ddb) > DUR_BEAT_TH:
            cat1.append(
                dict(
                    pitch=o["pitch"],
                    ch_o=o["ch"],
                    ch_u=u["ch"],
                    onset_b=round(ob(o), 3),
                    dur_bo=round(dbeats(o, tpq_o), 3),
                    dur_bu=round(dbeats(u, tpq_u), 3),
                    dev_b=round(ddb, 3),
                    dev_ms=round(ddb * ms_per_beat, 1),
                )
            )
        if abs(db) > BEAT_STRICT:
            cat2.append(
                dict(
                    pitch=o["pitch"],
                    ch_o=o["ch"],
                    ch_u=u["ch"],
                    onset_bo=round(ob(o), 3),
                    onset_bu=round(ub(u), 3),
                    off_b=round(db, 3),
                    off_ms=round(db * ms_per_beat, 1),
                )
            )
    chmis = [
        dict(
            pitch=orig[oi]["pitch"],
            ch_o=orig[oi]["ch"],
            ch_u=ours[ui]["ch"],
            onset_b=round(ob(orig[oi]), 3),
            dom_ch_u=dom.get(orig[oi]["ch"]),
        )
        for oi, ui, _ in matches
        if ours[ui]["ch"] != dom.get(orig[oi]["ch"])
    ]
    ch_mean = defaultdict(list)
    for n in orig:
        ch_mean[n["ch"]].append(n["pitch"])
    melody_ch = (
        max(ch_mean, key=lambda c: statistics.mean(ch_mean[c])) if ch_mean else None
    )
    voice = [p for p in chmis if p["ch_o"] == melody_ch]
    mismatch_table = [
        dict(
            orig_ch=oc,
            ours_ch=uc,
            count=ch_map[oc][uc],
            orig_prog=prog_o.get(oc),
            ours_prog=prog_u.get(uc),
            dominant=(uc == dom[oc]),
            mismatch=(uc != dom[oc]),
        )
        for oc in sorted(ch_map)
        for uc in sorted(ch_map[oc])
    ]
    # ③亚类：±N 半音邻近（变音记号丢失嫌疑）
    pitch_adj = Counter()
    pitch_adj_items = []
    for o in del_o:
        cand = [
            (u, u["pitch"] - o["pitch"])
            for u in add_u
            if abs(ub(u) - ob(o)) <= BEAT_STRICT
        ]
        if cand:
            u, dpp = min(cand, key=lambda x: abs(ub(x[0]) - ob(o)))
            pitch_adj[dpp] += 1
            if len(pitch_adj_items) < 200:
                pitch_adj_items.append(
                    dict(
                        pitch_o=o["pitch"],
                        pitch_u=u["pitch"],
                        dp=dpp,
                        onset_b=round(ob(o), 3),
                        ch_o=o["ch"],
                        ch_u=u["ch"],
                    )
                )
    cat1_short = [c for c in cat1 if c["dur_bo"] < 0.06]
    prob = set()
    for c in cat1:
        prob.add(("m", c["onset_b"], c["pitch"], c["ch_o"]))
    for c in cat2:
        prob.add(("m", c["onset_bo"], c["pitch"], c["ch_o"]))
    for c in chmis:
        prob.add(("m", c["onset_b"], c["pitch"], c["ch_o"]))
    for n in del_o:
        prob.add(("d", round(ob(n), 3), n["pitch"], n["ch"]))
    for n in add_u:
        prob.add(("a", round(ub(n), 3), n["pitch"], n["ch"]))
    total = max(len(orig), len(ours))
    # 结构判定：线性拍比扫描（是否整体变速/变拍误解）
    ratio_scan = {}
    for r in [0.5, 0.667, 0.75, 1.25, 1.333, 1.5, 1.6, 1.75, 2.0]:
        ours_t2 = [dict(u, pitch=u["pitch"] - dp) for u in ours]
        mr, _, _ = greedy(
            orig,
            ours_t2,
            lambda n: beats(n, tpq_o) * r,
            lambda n: beats(n, tpq_u),
            BEAT_STRICT,
        )
        ratio_scan[str(r)] = len(mr)
    best_r = max(ratio_scan, key=ratio_scan.get)
    res = dict(
        song_dir=song_name,
        files=dict(orig=orig_path, ours=ours_path),
        meta=dict(
            orig=meta_o,
            ours=meta_u,
            base_bpm=round(bpm, 2),
            ms_per_beat=round(ms_per_beat, 1),
            total_beats_orig=round(tot_bo, 1),
            total_beats_ours=round(tot_bu, 1),
            beats_ratio=round(tot_bu / tot_bo, 3) if tot_bo else None,
        ),
        match_space="beat（拍位·抗拍速表压平）",
        match_method=dict(
            strict=f"pitch+dp, onset±{BEAT_STRICT}beat", loose=f"onset±{BEAT_LOOSE}beat"
        ),
        global_dp_semitones=dp,
        dp_match_scores={str(k): v for k, v in sorted(dp_scores.items()) if v > 0},
        counts=dict(
            orig_notes=len(orig),
            ours_notes=len(ours),
            matched=len(matches),
            strict=len(m1),
            loose=len(m2g),
        ),
        cat1_duration_deviation=dict(
            n=len(cat1),
            n_shortsrc=len(cat1_short),
            threshold_beat=DUR_BEAT_TH,
            threshold_ms_at_base=round(DUR_BEAT_TH * ms_per_beat, 1),
            devs_ms=[c["dev_ms"] for c in cat1],
            items=cat1[:300],
        ),
        cat2_onset_offset=dict(
            n=len(cat2),
            threshold_beat=BEAT_STRICT,
            threshold_ms_at_base=round(BEAT_STRICT * ms_per_beat, 1),
            offs_ms=[c["off_ms"] for c in cat2],
            items=cat2[:300],
        ),
        cat3_add_del=dict(
            deleted=len(del_o),
            added=len(add_u),
            pitch_adjacent=dict(
                hist={str(k): v for k, v in sorted(pitch_adj.items())},
                items=pitch_adj_items,
            ),
            deleted_items=[
                dict(
                    onset_b=round(ob(n), 3),
                    dur_b=round(dbeats(n, tpq_o), 3),
                    pitch=n["pitch"],
                    ch=n["ch"],
                )
                for n in del_o[:200]
            ],
            added_items=[
                dict(
                    onset_b=round(ub(n), 3),
                    dur_b=round(dbeats(n, tpq_u), 3),
                    pitch=n["pitch"],
                    ch=n["ch"],
                )
                for n in add_u[:200]
            ],
        ),
        cat4_channel_mismatch=dict(
            table=mismatch_table,
            dominant_map={str(k): v for k, v in dom.items()},
            n_mismatch_pairs=len(chmis),
            pairs=chmis[:200],
        ),
        cat5_voice_change=dict(melody_ch=melody_ch, n=len(voice), pairs=voice[:200]),
        cat6_ratio=dict(
            problem_notes=len(prob), total=total, ratio=round(len(prob) / total, 4)
        ),
        structural=dict(
            total_beats_orig=round(tot_bo, 1),
            total_beats_ours=round(tot_bu, 1),
            beats_ratio=round(tot_bu / tot_bo, 3) if tot_bo else None,
            ratio_scan=ratio_scan,
            best_ratio=best_r,
            best_ratio_matched=ratio_scan[best_r],
        ),
    )
    with open(out_json, "x", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    if report_path:
        L = [
            "# MIDI 往返的起音偏移\n",
            f"- 匹配 {len(matches)}（严格 {len(m1)} + 宽松 {len(m2g)}），参考速度 {bpm:.1f} BPM（1拍={ms_per_beat:.0f}ms）",
            f"- onset 偏移>阈值 事件数：{len(cat2)}\n",
            "## 前 20 个 onset 偏移事件\n",
            "| # | 音高 | 原ch→我ch | 原拍位 | 我拍位 | 偏移(拍) | 偏移(ms@曲速) |",
            "|---|------|----------|--------|--------|---------|--------------|",
        ]
        for i, c in enumerate(cat2[:20], 1):
            L.append(
                f"| {i} | {c['pitch']} | {c['ch_o']}→{c['ch_u']} | {c['onset_bo']:.3f} | {c['onset_bu']:.3f} | {c['off_b']:+.3f} | {c['off_ms']:+.1f} |"
            )
        offs = [c["off_b"] for c in cat2]
        L += ["", "## 根因推断\n"]
        if offs:
            pos = sum(1 for x in offs if x > 0)
            L.append(
                f"- 方向：延后 {pos}/{len(offs)}，提前 {len(offs) - pos}/{len(offs)}"
            )
            L.append(
                f"- 偏移量(拍)：min={min(offs):+.3f} med={statistics.median(offs):+.3f} max={max(offs):+.3f}"
            )
            grid = 0.25  # 16分音符=0.25拍（L:1/16）
            snap = sum(
                1 for x in offs if abs(x % grid) < 0.02 or abs(x % grid - grid) < 0.02
            )
            L.append(f"- 偏移落在16分网格(0.25拍)整数倍：{snap}/{len(offs)}")
        L.append(
            f"- 平移事件通道偏离主导映射数：{sum(1 for c in cat2 if c['ch_u'] != dom.get(c['ch_o']))}/{len(cat2)}"
        )
        L.append(f"- 通道主导映射：{dom}")
        with open(report_path, "x", encoding="utf-8") as f:
            f.write("\n".join(L) + "\n")
    print(
        f"V3 {song_name}: dp={dp:+d} matched={len(matches)} cat1={len(cat1)} cat2={len(cat2)} +-{len(add_u)}/{len(del_o)} chmis={len(chmis)} voice={len(voice)} ratio={res['cat6_ratio']['ratio']}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("rendered", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("report", type=Path, nargs="?")
    args = parser.parse_args()
    compare_files(args.original, args.rendered, args.output, args.report)


if __name__ == "__main__":
    main()
