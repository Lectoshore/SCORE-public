"""将输入转成五线谱 MusicXML 母谱。_Convert the input to a MusicXML staff master.
导出可编辑谱并回读核对。_Export an editable score and verify the round trip.
"""

import argparse
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

from audit import xml_value
from exchange import NOTATION_DATA, decode, encode, pack
from jianpu_xml import FIELD
from jianpu_xml import convert as convert_clefs
from masters import schema_check
from native_input import import_text

TEXT = {".abc", ".123"}
XML = {".musicxml", ".xml"}


def staff_source(
    source,
    companion,
    work,
    optical_kind="auto",
    optical_key="auto",
    compare_edition=False,
):
    """返回母谱路径。_Return the path to the master score.
    可直接复用五线谱 XML，须只读。_Treat a reused staff XML file as read-only.
    """
    from optical_input import SUFFIXES as OPTICAL_SUFFIXES
    from optical_input import import_optical

    if source.suffix.lower() in OPTICAL_SUFFIXES:
        master = work / "recognized.musicxml"
        info = import_optical(
            source,
            master,
            kind=optical_kind,
            key=optical_key,
            compare_edition=compare_edition,
        )
        # 简谱已按各小节调号换算实音。_Jianpu uses each bar’s key to recover concert pitch.
        # 全曲套用起始调会抹掉转调。_Applying the initial key throughout would erase modulations.
        if info["kind"] == "staff" and optical_key != "auto":
            from tonality import resolve

            adjusted = work / "keyed.musicxml"
            resolve(master, adjusted, optical_key)
            return adjusted
        return master
    if source.suffix.lower() in {".mid", ".midi"}:
        from midi_input import import_midi

        master = work / "master.musicxml"
        import_midi(source, master)
        return master
    if source.suffix.lower() in XML:
        # 简谱 XML 另存原谱号。_Jianpu XML saves the original clefs in a separate field.
        # 缺少记录就无法可靠还原谱表。_Restoring the staff reliably requires that record.
        doc = ET.parse(source)
        field = doc.find(
            f"identification/miscellaneous/miscellaneous-field[@name='{FIELD}']"
        )
        if field is not None:
            master = work / "master.musicxml"
            convert_clefs(source, master, False)
            return master
        if doc.find(".//clef/sign[.='jianpu']") is not None:
            raise ValueError("此简谱 MusicXML 缺少恢复原谱号的记录")
        return source
    if source.suffix not in TEXT:
        raise ValueError("输入格式应为图片、PDF、MIDI、MusicXML、ABC 或 Dolce .123")
    master = work / "master.musicxml"
    if companion is None:
        # 无项目标记时按原生格式读取。_Use the native reader for unmarked text.
        # 带版本标记的谱须匹配同版补充数据。_Versioned text needs matching notation data.
        # 数据可内嵌或单独提供。_The data can be embedded or supplied separately.
        lines = source.read_text().splitlines()
        embedded = any(line.startswith(NOTATION_DATA) for line in lines)
        linked = any(
            line.startswith(("% SCORES edition ", "% SCORES notation-sha256 "))
            for line in lines
        )
        if not embedded and not linked:
            import_text(source, master)
            return master
        if not embedded:
            companion = source.parent / "notation.json"
            if not companion.is_file():
                raise ValueError(
                    "普通文本谱缺少记谱补充数据。请使用本项目单文件版，或提供同版 notation.json"
                )
    decode(source, companion, master)
    return master


def convert(
    source,
    dest,
    *,
    numbered=False,
    companion=None,
    optical_kind="auto",
    optical_key="auto",
    compare_edition=False,
):
    """确认导出文件能恢复当前母谱。_Check that the export restores the current master.
    另行评估图片识读和 MIDI 量化误差。_Assess image recognition and MIDI quantization errors separately.
    """
    if source.resolve() == dest.resolve():
        raise ValueError("输入和输出应使用不同的文件")
    kind = dest.suffix.lower()
    if kind not in TEXT | XML or (numbered and kind not in XML):
        raise ValueError(
            "支持导出 .abc、.123 或 .musicxml。--numbered 用于简谱 MusicXML"
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    # 候选文件与目标放在同一文件系统。_Stage the file on the destination filesystem.
    # 校验失败时保留上次成功的版本。_Keep the last good export if validation fails.
    with TemporaryDirectory(prefix=".scores-", dir=dest.parent) as staging:
        work = Path(staging)
        master = staff_source(
            source, companion, work, optical_kind, optical_key, compare_edition
        )
        schema_check(master)
        candidate = work / ("result" + kind)
        checked = work / "checked.musicxml"
        if kind in TEXT:
            bundle = work / "text"
            encode(master, bundle)
            pack(bundle / ("score" + kind), bundle / "notation.json", candidate)
            # 仅回读单文件，排除对临时 notation.json 的依赖。_Read the export without the temporary notation.json.
            decode(candidate, None, checked)
        elif numbered:
            convert_clefs(master, candidate, True)
            schema_check(candidate)
            convert_clefs(candidate, checked, False)
        else:
            shutil.copyfile(master, candidate)
            checked = candidate
        schema_check(checked)
        if xml_value(ET.parse(master).getroot()) != xml_value(
            ET.parse(checked).getroot()
        ):
            raise ValueError("导出后回读与输入母谱不一致")
        candidate.replace(dest)


if __name__ == "__main__":
    from tonality import KEYS, MINOR_KEYS

    parser = argparse.ArgumentParser(
        description="五线谱、简谱和 ABC 保真互转，每次写出前回读检查。"
    )
    parser.add_argument(
        "source",
        type=Path,
        help="图片、PDF、MIDI、MusicXML、项目单文件，或带 notation.json 的文本谱",
    )
    parser.add_argument("dest", type=Path, help="输出后缀 .abc、.123 或 .musicxml")
    parser.add_argument(
        "--numbered", action="store_true", help="输出使用简谱谱号的 MusicXML"
    )
    parser.add_argument(
        "--notation", type=Path, help="输入文本对应的外置 notation.json"
    )
    parser.add_argument(
        "--source-kind",
        choices=("auto", "staff", "numbered"),
        default="auto",
        help="印刷原件谱种，默认自动判断",
    )
    parser.add_argument(
        "--source-key",
        choices=["auto", *KEYS, *MINOR_KEYS],
        default="auto",
        help="手动确认原件调号，例如 D、Bb 或 Em。简谱会保留后续转调",
    )
    parser.add_argument(
        "--compare-edition", action="store_true", help="逐页核对已收录的公开五线谱版本"
    )
    args = parser.parse_args()
    try:
        convert(
            args.source,
            args.dest,
            numbered=args.numbered,
            companion=args.notation,
            optical_kind=args.source_kind,
            optical_key=args.source_key,
            compare_edition=args.compare_edition,
        )
    except (ValueError, KeyError, ET.ParseError) as exc:
        parser.exit(1, f"转换失败：{exc}\n")
    print(args.dest)
