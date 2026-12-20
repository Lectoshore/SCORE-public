"""兼容旧目录式逐音检查。新的单曲任务可直接调用 toolabc_note_check_20261021.py。"""

import argparse
from pathlib import Path

# 旧脚本曾暴露这些辅助函数，保留旧的导入方式，匹配和统计只维护一份实现。
from toolabc_note_check_20261021 import (
    BEAT_LOOSE,
    BEAT_STRICT,
    DUR_BEAT_TH,
    beats,
    compare_files,
    dbeats,
    greedy,
    parse_midi,
)

__all__ = [
    "BEAT_LOOSE",
    "BEAT_STRICT",
    "DUR_BEAT_TH",
    "beats",
    "compare_files",
    "dbeats",
    "greedy",
    "parse_midi",
    "find_one",
    "main",
]


def find_one(directory, suffix):
    candidates = [path for path in directory.rglob("*" + suffix) if path.is_file()]
    if len(candidates) != 1:
        raise ValueError(
            f"目录中需恰好有一份以 {suffix} 结尾的文件，找到 {len(candidates)} 份。"
        )
    return candidates[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--report", "--song02-md", dest="report", type=Path)
    args = parser.parse_args()
    original = find_one(args.directory, "_原始MIDI_源.mid")
    rendered = find_one(args.directory, "_原样本_plain.mid")
    compare_files(
        original, rendered, args.output, args.report, song_name=args.directory.name
    )


if __name__ == "__main__":
    main()
