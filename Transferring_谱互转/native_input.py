"""读取不带补充数据的文本谱。_Read text scores without supplementary notation data.
核对单声部首调简谱或标明声部的多声部 ABC。_Check single-voice movable-do jianpu or multivoice ABC with explicit voice labels.
"""

import re
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from abc_source_check import xml_events
from audit import compare
from exchange import KEYS, MINOR_KEYS, key_field, read_token
from masters import correct_abc, schema_check
from native_trial import abc_tool, dolce


def key_name(label):
    label = label.strip()
    if label.startswith("6="):
        label = label[2:] + "m"
    if label.startswith("1="):
        label = label[2:]
    if label in MINOR_KEYS:
        fifths = MINOR_KEYS.index(label) - 7
        return key_field(fifths, "minor", "123"), fifths, "minor"
    if label in KEYS:
        return "1=" + label, KEYS.index(label) - 7, "major"
    raise ValueError(f"需要明确的首调或小调调名，收到 {label!r}")


def numbered_input(path, work, output):
    # 逐小节用调号与拍号核对 Dolce 输出。_Check each bar of Dolce output against its active key and meter.
    # 带补充数据的谱交给 exchange.decode。_Use exchange.decode for scores with notation data.
    # 这样能保留乐器和排版信息。_This preserves instrument and layout details.
    key = meter = None
    rows = []
    bars = []
    words = []
    seen_voice = False
    for line in path.read_text().splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("%"):
            rows.append(line)
            continue
        if re.match(r"^[A-Za-z]:", stripped):
            field, value = stripped.split(":", 1)
            if field == "K":
                label, fifths, mode = key_name(value)
                key = (fifths, mode)
                stripped = "K:" + label
            elif field == "M":
                meter = value.strip()
            elif field == "V":
                if seen_voice:
                    raise ValueError(
                        "外来多声部简谱请先校订为 MusicXML，或使用已验证的单文件交换谱"
                    )
                seen_voice = True
            elif field not in {"X", "Q", "T", "C"}:
                raise ValueError(f"普通简谱入口尚未核验字段 {field}:")
            rows.append(stripped)
            continue
        if key is None or meter is None:
            raise ValueError("输入简谱需要先声明 K: 首调和 M: 拍号")
        normalized = []
        for token in stripped.partition("%")[0].split():
            if token.startswith("[K:") and token.endswith("]") and not words:
                label, fifths, mode = key_name(token[3:-1])
                key = fifths, mode
                normalized.append("[K:" + label + "]")
            elif token in {"|", "|]"}:
                if not words:
                    raise ValueError("意外的空小节")
                bars.append((key, meter, words))
                words = []
                normalized.append(token)
            elif token.startswith("[M:") and token.endswith("]") and not words:
                meter = token[3:-1]
                normalized.append(token)
            else:
                words.append(token)
                normalized.append(token)
        rows.append(" ".join(normalized))
    if not bars or words:
        raise ValueError("输入简谱需要完整小节和小节线")
    staged = work / "input.123"
    staged.write_text("\n".join(rows) + "\n")
    raw = work / "reader.musicxml"
    dolce(staged, raw, work / "reader.log")
    tree = ET.parse(raw)
    root = tree.getroot()
    actual = root.findall("part/measure")
    if len(root.findall("part")) != 1 or len(actual) != len(bars):
        raise ValueError("外部读取器改变了声部或小节数")
    divisions = 1
    actual_key = None
    actual_meter = None
    for i, (bar, ((fifths, mode), meter, tokens)) in enumerate(zip(actual, bars), 1):
        k = bar.find("attributes/key")
        if fifths >= 5 and (mode == "minor" or actual_key == (fifths, "minor")):
            # 关系大小调共用调号。_Relative major and minor keys share a key signature.
            # Dolce 漏掉调式变化时按原标注补回。_Restore any mode changes Dolce missed from the source markings.
            if (
                k is None
                and actual_key is not None
                and actual_key[0] == fifths
                and actual_key[1] != mode
            ):
                from tonality import attrs_of, set_key

                attrs = attrs_of(bar)
                set_key(attrs, fifths, mode)
                k = attrs.find("key")
            if k is not None and int(k.findtext("fifths")) == fifths:
                mode_node = k.find("mode")
                if mode_node is None:
                    mode_node = ET.SubElement(k, "mode")
                mode_node.text = mode
        if k is not None:
            actual_key = int(k.findtext("fifths")), k.findtext("mode", "major")
        t = bar.find("attributes/time")
        if t is not None:
            actual_meter = t.findtext("beats") + "/" + t.findtext("beat-type")
        if actual_key != (fifths, mode) or actual_meter != meter:
            raise ValueError(f"第 {i} 小节的首调或拍号与原件不同")
        expected = []
        carry = {}
        for token in tokens:
            pitches, ties, length = read_token(token, "123", fifths, carry, {}, False)
            expected.extend(
                (p, length, j > 0, start)
                for j, (p, start) in enumerate(zip(pitches, ties))
            )
        divisions = int(bar.findtext("attributes/divisions", str(divisions)))
        read = []
        for n in bar.findall("note"):
            p = n.find("pitch")
            pitch = (
                (
                    p.findtext("step"),
                    int(p.findtext("alter", "0")),
                    int(p.findtext("octave")),
                )
                if p is not None
                else None
            )
            read.append(
                (
                    pitch,
                    Fraction(int(n.findtext("duration", "0")), divisions),
                    n.find("chord") is not None,
                    n.find("tie[@type='start']") is not None,
                )
            )
        if expected != read:
            raise ValueError(f"第 {i} 小节的级数、时值或延音与独立读取器不一致")
    root.set("version", "4.0")
    tree.write(output, encoding="utf-8", xml_declaration=True)
    schema_check(output)


def import_text(source, output):
    with TemporaryDirectory(dir=output.parent, prefix=".native-input-") as tmp:
        work = Path(tmp)
        if source.suffix == ".123":
            numbered_input(source, work, output)
            return
        if not any(line.startswith("[V:") for line in source.read_text().splitlines()):
            raise ValueError(
                "请上传带 [V:…] 声部标记的多声部 ABC，或提供同版记谱补充数据"
            )
        raw = work / "reader.musicxml"
        abc_tool("abc2xml", [source], raw, work / "reader.log")
        doc = ET.parse(raw).getroot()
        doc.set("version", "4.0")
        detail = {}
        expected = correct_abc(source, doc, detail)
        headers = []
        for line in source.read_text().splitlines():
            if line.startswith("[V:"):
                break
            headers.append(line)
        misc = ET.SubElement(doc.find("identification"), "miscellaneous")
        ET.SubElement(
            misc, "miscellaneous-field", name="SCORES.source-abc-header"
        ).text = "\n".join(headers)
        ET.indent(doc, space="  ")
        ET.ElementTree(doc).write(output, encoding="utf-8", xml_declaration=True)
        schema_check(output)
        if any(
            m["matched"] != m["source"] or m["matched"] != m["returned"]
            for m in compare(expected, xml_events(output)).values()
        ):
            raise ValueError("正典 ABC 的逐音导入核验失败")
