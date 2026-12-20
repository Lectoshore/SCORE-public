"""离线验证 MIDI → ABC → MIDI 往返。工作台只导入 FLAGS，不启动这里的批处理。"""

import argparse
import json
import os
import subprocess
import sys
from collections import defaultdict, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASELINE = HERE.parents[1]
SOURCES = BASELINE / "样本_fixtures"
OUTPUT = BASELINE / "本地往返"
D_ABC, D_MID, D_CHK, D_TMP = (OUTPUT / name for name in ("abc", "mid", "check", "work"))
PY = sys.executable

# -k 0 让量化器按无升降号的调号输出显式变音记号。工作台随后从指挥轨恢复转调，
# 此处的 0 不能当成原曲的调性判断。参数应与生产路径的 midi2abc 调用同步核验。
FLAGS = ["-aul", "16", "-bps", "1", "-nb", "-nt", "-s", "-k", "0"]


def die(msg):
    raise SystemExit(msg)


def run(cmd, log_path, err_tail=400):
    args = [os.fspath(arg) for arg in cmd]
    result = subprocess.run(args, capture_output=True, text=True, errors="replace")
    with open(log_path, "a", encoding="utf-8") as log:
        log.write(f"$ {' '.join(args)}\nrc={result.returncode}\n")
        log.write(f"[stdout]\n{result.stdout}\n[stderr]\n{result.stderr}\n\n")
    if result.returncode:
        die(
            f"{args[0]} 执行失败，退出码 {result.returncode}。{result.stderr[-err_tail:]}"
        )
    return result


def midi_stem_fix(src, dst, log):
    """删掉没有对应起音的止音，在曲尾补齐悬停音。全部修复仅写入量化器副本。"""
    import mido

    mid = mido.MidiFile(src)
    if mid.type not in (0, 1) or mid.ticks_per_beat <= 0:
        die("仅支持按 PPQN 计时的 0 型和 1 型 MIDI。")
    fixed = mido.MidiFile(type=mid.type, ticks_per_beat=mid.ticks_per_beat)
    n_close = n_drop = 0
    for track in mid.tracks:
        # 转成绝对 tick 后再过滤，防止删掉一条消息时把后续音符整体提前。
        events = []
        active = defaultdict(deque)
        tick = 0
        for index, msg in enumerate(track):
            tick += msg.time
            if msg.type == "note_on" and msg.velocity:
                active[msg.channel, msg.note].append((tick, msg))
            elif msg.type in {"note_on", "note_off"}:
                queue = active[msg.channel, msg.note]
                if not queue:
                    n_drop += 1
                    continue
                queue.popleft()
            events.append((tick, index, msg))

        # 没有止音的极短尾音可能被量化成休止。给它至少半个十六分音符，
        # 带来的音长偏差由往返检查报告保留，正常闭合的音符保持原值。
        min_length = max(1, mid.ticks_per_beat // 8)
        for queue in active.values():
            for start, note in queue:
                off = mido.Message(
                    "note_off", channel=note.channel, note=note.note, velocity=0
                )
                events.append(
                    (max(tick, start + min_length), len(track) + n_close, off)
                )
                n_close += 1

        repaired = fixed.add_track()
        last = 0
        for tick, _, msg in sorted(events, key=lambda event: event[:2]):
            repaired.append(msg.copy(time=tick - last))
            last = tick
    fixed.save(dst)
    with open(log, "a", encoding="utf-8") as output:
        output.write(
            f"[预修] {Path(src).name} 补止音 {n_close}，剔除孤立止音 {n_drop}\n"
        )
    return n_close, n_drop


def inject_render(canonical_abc, vmap, out_abc):
    """渲染副本补上曲号、MIDI 通道和音色，保留工作台需要的原始 ABC。"""
    lines = ["X:1"]
    for line in Path(canonical_abc).read_text(encoding="utf-8").split("\n"):
        lines.append(line)
        if line.startswith("V:") and " nm=" in line:
            voice = vmap[line.split()[0][2:]]
            # Mido 通道从 0 起算，abc2midi 指令从 1 起算。
            lines.append(f"%%MIDI channel {voice['channel'] + 1}")
            lines.append(f"%%MIDI program {voice['program']}")
    Path(out_abc).write_text("\n".join(lines), encoding="utf-8")
    return out_abc


def checked_tag(tag):
    """清单标签只用于本地文件名，不允许借此切换输出目录。"""
    if (
        not isinstance(tag, str)
        or not tag.strip()
        or tag in {".", ".."}
        or "/" in tag
        or "\\" in tag
        or not tag.isprintable()
    ):
        die("标签须为非空的单个文件名。")
    return tag


def find_piece(i, source_dir):
    """兼容按曲目编号组织的本地目录。缺少或重复的编号都需要调用者明确选择。"""
    name = f"首{i:02d}"
    names = {name, name + "_原始MIDI_源"}
    matches = [
        p
        for p in Path(source_dir).rglob("*")
        if p.stem in names and p.suffix.lower() in {".mid", ".midi"} and p.is_file()
    ]
    if len(matches) != 1:
        die(f"{name} 找到 {len(matches)} 份输入，请用 --source 明确指定一份 MIDI。")
    return matches[0]


def run_piece(i, source_dir=SOURCES):
    return run_one(f"首{i:02d}", find_piece(i, source_dir))


def run_one(tag, src, d_abc=None, d_mid=None, d_chk=None, d_tmp=None):
    """运行单份本地 MIDI，返回原有计数字段及命令日志。已存在的同名产物不覆盖。"""
    checked_tag(tag)
    src = Path(src).resolve()
    if not src.is_file() or src.suffix.lower() not in {".mid", ".midi"}:
        die(f"找不到 MIDI 输入 {src}")
    abc, mid, check, work = map(
        Path, (d_abc or D_ABC, d_mid or D_MID, d_chk or D_CHK, d_tmp or D_TMP)
    )
    for folder in (abc, mid, check, work):
        folder.mkdir(parents=True, exist_ok=True)
    fixed = work / f"{tag}_预修.mid"
    raw = work / f"{tag}_raw.abc"
    canonical = abc / f"{tag}_工具族正典_20261021.abc"
    mapping = work / f"{tag}_声部映射_20261021.json"
    render = work / f"{tag}_渲染载体.abc"
    rendered = mid / f"{tag}_工具族渲染_20261021.mid"
    report = check / f"{tag}_工具族对拍_20261021.json"
    log = work / f"{tag}_工具链日志_20261021.log"
    for path in (fixed, raw, canonical, mapping, render, rendered, report, log):
        if os.path.lexists(path):
            die(f"输出已存在，请换用新的标签或输出目录。{path}")
    log.touch(exist_ok=False)

    closed, dropped = midi_stem_fix(src, fixed, log)
    run(["midi2abc", fixed, *FLAGS, "-o", raw], log)
    run(
        [PY, HERE / "toolabc_canonicalize_20261021.py", raw, fixed, canonical, mapping],
        log,
    )
    voices = json.loads(mapping.read_text(encoding="utf-8"))["voices"]
    inject_render(canonical, voices, render)
    run(["abc2midi", render, "-o", rendered], log)
    # 始终和用户提供的原始 MIDI 比较，预修、量化和渲染的误差都应被统计。
    run([PY, HERE / "toolabc_note_check_20261021.py", src, rendered, report], log)
    data = json.loads(report.read_text(encoding="utf-8"))
    counts = data["counts"]
    return {
        "piece": tag,
        "fixed_note_off": closed,
        "dropped_orphans": dropped,
        "orig": counts["orig_notes"],
        "ours": counts["ours_notes"],
        "matched": counts["matched"],
        "match_rate": round(counts["matched"] / counts["orig_notes"], 4),
        "dp": data["global_dp_semitones"],
        "cat1": data["cat1_duration_deviation"]["n"],
        "cat2": data["cat2_onset_offset"]["n"],
        "cat3_del": data["cat3_add_del"]["deleted"],
        "cat3_add": data["cat3_add_del"]["added"],
        "cat4": data["cat4_channel_mismatch"]["n_mismatch_pairs"],
        "cat5": data["cat5_voice_change"]["n"],
        "cat6": data["cat6_ratio"]["ratio"],
        "beats_ratio": data["structural"]["beats_ratio"],
        "stderr_midi2abc": log.read_text(encoding="utf-8"),
    }


def read_pool(path):
    """本地清单中的相对路径以清单所在目录为准，兼容旧版绝对路径。"""
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        die("清单必须是非空的 JSON 数组。")
    tags = set()
    for item in rows:
        if not isinstance(item, dict) or not isinstance(item.get("src"), str):
            die("清单每项都需要 tag 和 src。")
        tag = checked_tag(item.get("tag"))
        if tag in tags:
            die(f"清单标签重复 {tag}")
        tags.add(tag)
        item["src"] = path.parent / item["src"]
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="单份 MIDI 输入")
    parser.add_argument("--tag", help="单曲文件名前缀，默认使用原文件名")
    parser.add_argument(
        "--pool", nargs=2, metavar=("MANIFEST", "LABEL"), help="批处理清单和批次名"
    )
    parser.add_argument("--output-dir", type=Path, default=OUTPUT, help="输出目录")
    parser.add_argument(
        "--input-dir", type=Path, default=SOURCES, help="按编号查找本地 MIDI 的目录"
    )
    parser.add_argument("bounds", nargs="*", type=int, help="本地曲目起止编号，含两端")
    args = parser.parse_args()
    if sum(bool(v) for v in (args.source, args.pool, args.bounds)) != 1:
        parser.error("请在 --source、--pool 和起止编号中选择一种输入方式。")
    if args.tag is not None and not args.source:
        parser.error("--tag 仅用于 --source。")

    output = args.output_dir
    if args.source:
        jobs = [{"tag": args.tag or args.source.stem, "src": args.source}]
    elif args.pool:
        manifest, label = args.pool
        output = output / checked_tag(label)
        jobs = read_pool(Path(manifest).resolve())
    else:
        if len(args.bounds) != 2 or not 1 <= args.bounds[0] <= args.bounds[1]:
            parser.error("请输入两个依次递增的正整数编号。")
        lo, hi = args.bounds
        jobs = [
            {"tag": f"首{i:02d}", "src": find_piece(i, args.input_dir)}
            for i in range(lo, hi + 1)
        ]

    folders = [output / name for name in ("abc", "mid", "check", "work")]
    summary = folders[2] / "汇总_20261021.json"
    if not args.source and os.path.lexists(summary):
        die(f"批次汇总已存在，请换用新的批次或目录。{summary}")
    rows = []
    for job in jobs:
        row = run_one(job["tag"], job["src"], *folders)
        row["stratum"] = job.get("stratum", "")
        rows.append(row)
        print(
            f"{row['piece']} 起音匹配 {row['matched']}/{row['orig']}，整体移调 {row['dp']} 半音"
        )
    if not args.source:
        with summary.open("x", encoding="utf-8") as sink:
            json.dump(rows, sink, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
