# 开审！谁把鼓手塞进了钢琴声部？

先按[单曲说明](../使用说明_README.md)准备环境。下例沿用其中的 `python_bin`、`scripts` 和 `out`，只处理自己提供的 MIDI。仓库不附带私有曲库。

```bash
"$python_bin" -B "$scripts/pool_sample40_20261021.py" \
  ./我的素材 "$out/manifest.json" --count 40
"$python_bin" -B "$scripts/toolabc_driver_20261021.py" \
  --pool "$out/manifest.json" trial --output-dir "$out"
```

抽样只扫描指定目录的第一层，按变拍、变速、鼓、多声部和普通分组，数量不足就取实际数量。默认种子为 `20261021`。清单中的 `tag` 须唯一，`src` 相对清单所在目录解析。报告在 `$out/trial/check/`。清单、报告及日志包含本机素材信息，请留在本地。

| 脚本 | 管什么 |
| --- | --- |
| `pool_sample40_20261021.py` | 从本地目录生成抽样清单 |
| `toolabc_driver_20261021.py` | 预修 MIDI 副本、调用量化器、渲染和统计，提供工作台使用的 `FLAGS` |
| `toolabc_canonicalize_20261021.py` | 按小节交错排列 ABC 声部，保存轨道、通道与音色映射。工作台也调用它 |
| `toolabc_note_check_20261021.py` | 接受原 MIDI、渲染 MIDI、输出 JSON 三个路径，第四个可选参数写 Markdown 报告 |
| `note_check_v3_基准副本_20261021.py` | 兼容旧目录，查找唯一一对 `*_原始MIDI_源.mid` 和 `*_原样本_plain.mid` |
| `frame_audit5_20261021.py` | 接受窗口清单和输出 JSON。核对起音，并单列全曲各通道音符数 |

窗口清单是 JSON 数组。每项需有 `tag`、`src`、`rendered`、`canonical`、`bar_lo`、`bar_hi`，三个文件路径相对执行目录解析。两个历史字段名虽带 `bar`，实际按四分音符计数，左闭右开。检查前四拍就填 0 和 4。

逐音报告的严格窗口为 ±0.12 拍，剩余音符再用 ±0.75 拍补配。窗口检查独立使用 ±1/8 拍，不搜索整体移调。别把补配也算进严格命中率。
