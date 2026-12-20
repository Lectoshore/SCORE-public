"""按曲目特征分层抽样，生成 toolabc_driver 可读取的本地清单。"""

import argparse
import json
import os
import random
from collections import Counter
from pathlib import Path

import mido

SEED = 20261021
N_TARGET = 40
PER_STRATUM = 7


def features(path):
    """按优先级分层，每份 MIDI 只占用一个类别的配额。"""
    mid = mido.MidiFile(path)
    channels = set()
    drum_notes = tempos = notes = 0
    meters = []
    for track in mid.tracks:
        for msg in track:
            if msg.type == "note_on" and msg.velocity > 0:
                notes += 1
                channels.add(msg.channel)
                if msg.channel == 9:
                    drum_notes += 1
            elif msg.type == "time_signature":
                meters.append(f"{msg.numerator}/{msg.denominator}")
            elif msg.type == "set_tempo":
                tempos += 1
    summary = {
        "notes": notes,
        "channels": len(channels),
        "drum_notes": drum_notes,
        "n_ts": len(meters),
        "ts_events": sorted(set(meters)),
        "n_tempo": tempos,
        "tpq": mid.ticks_per_beat,
    }
    if len(meters) > 1:
        category = "变拍"
    elif tempos > 4:
        category = "变速"
    elif drum_notes > 50:
        category = "鼓"
    elif len(channels) >= 5:
        category = "多声部"
    else:
        category = "普通"
    return category, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="含 .mid 或 .midi 的目录，仅扫描当前层"
    )
    parser.add_argument("output", type=Path, help="本地清单 JSON")
    parser.add_argument("--count", type=int, default=N_TARGET)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if not args.directory.is_dir() or args.count <= 0:
        parser.error("请选择存在的素材目录，并将抽样数设为正数。")
    rows = []
    for path in sorted(args.directory.iterdir()):
        if not path.is_file() or path.suffix.lower() not in {".mid", ".midi"}:
            continue
        try:
            category, summary = features(path)
            if not summary["notes"]:
                raise ValueError("没有起音")
        except (OSError, ValueError, EOFError, KeyError, IndexError) as exc:
            print(f"跳过 {path.name}，原因 {exc}")
            continue
        rows.append((path, category, summary))
    if not rows:
        parser.error("没有可抽样的 MIDI。")

    # 排序后用局部随机数生成器洗牌，保证同样的目录与种子可以复现。
    random.Random(args.seed).shuffle(rows)
    picked = []
    counts = Counter()
    for category in ("变拍", "变速", "鼓", "多声部", "普通"):
        for row in rows:
            if len(picked) >= args.count or counts[category] >= PER_STRATUM:
                break
            if row[1] == category:
                picked.append(row)
                counts[category] += 1
    # 类别样本不足时，从其余候选中补满；整个目录不足时只写实际数量。
    for row in rows:
        if len(picked) >= args.count:
            break
        if row not in picked:
            picked.append(row)
            counts[row[1]] += 1
    manifest = [
        {
            "tag": f"选{index:02d}",
            "src": os.path.relpath(path, args.output.parent),
            "stratum": category,
            "features": summary,
        }
        for index, (path, category, summary) in enumerate(picked, 1)
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
    print(f"已取样 {len(picked)} 份，分层 {dict(counts)}，清单写入 {args.output}")


if __name__ == "__main__":
    main()
