# MIDI 出门一趟，回来还认得亲妈吗？

这套离线工具把 MIDI 转成多声部 ABC，再渲染回 MIDI，逐个核对起音。它能告诉你哪几个音丢了、哪一拍迟到了、鼓有没有跑错通道。

**工作台**复用这里的量化参数和 ABC 整理脚本，再恢复拍号、转调和速度，生成 MusicXML 母谱。只想转谱、看谱或改谱，可直接看[工作台说明](../临时前端_Self_designed_Frontend/README.md)。

## 用一份自己的 MIDI 试跑

请从项目根目录执行，把第一行改成你有权使用的文件。需要项目内 Python、Mido 和宿主机的 `midi2abc`、`abc2midi`。

```bash
source_midi="./我的练习.mid"
python_bin="$PWD/.conda/envs/SCORES/bin/python"
scripts="$PWD/Transferring_谱互转/tools/midi-baseline"
out=$(mktemp -d "$PWD/往返试验_roundtrip.XXXXXXXX")
"$python_bin" -B "$scripts/toolabc_driver_20261021.py" \
  --source "$source_midi" --tag demo --output-dir "$out"
printf '结果目录 %s\n' "$out"
```

`abc/` 是整理后的谱，`mid/` 是回放文件，`check/` 是逐音报告，`work/` 保存量化器输入、声部映射和诊断。重试请换目录或标签，别让第二场演出把第一场盖掉。

## 满分也先别开香槟

离线报告先尝试整体移调，再按严格和宽松两个窗口匹配。请一起看 `global_dp_semitones`、`counts.strict` 和 `counts.loose`。起音全中仍可能有音长、力度或踏板差异。工作台另外按同分谱、同音高、相差不超过八分之一个四分音符统计，两种口径请分开读。

[批量抽样、检查窗口与脚本分工](实验_midi2abc工具族_20261021/说明_README.md)
