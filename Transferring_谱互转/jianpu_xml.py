"""在 MusicXML 中切换五线谱与简谱谱号。_Switch between staff and jianpu clefs in MusicXML.
保持音符和调号不变，并可还原原谱号。_Preserve notes, keys, and enough data to restore the clefs.
"""

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from exchange import compact

FIELD = "SCORES.original-clefs.v1"


def identification(root):
    ident = root.find("identification")
    if ident is None:
        ident = ET.Element("identification")
        index = next(
            i
            for i, child in enumerate(root)
            if child.tag in {"defaults", "credit", "part-list"}
        )
        root.insert(index, ident)
    return ident


def clefs(root):
    # 同一小节可有多谱表或中途换谱号。_A bar can span staves or contain clef changes.
    # 记录分谱、小节号及谱号出现顺序。_Record the part, bar number, and clef order.
    for part in root.findall("part"):
        for bar in part.findall("measure"):
            for i, clef in enumerate(bar.findall("attributes/clef")):
                yield (part.get("id"), bar.get("number"), i), clef


def convert(source, output, numbered):
    tree = ET.parse(source)
    root = tree.getroot()
    if root.tag != "score-partwise" or root.get("version") != "4.0":
        raise ValueError("Expected a MusicXML 4.0 partwise master")
    field = root.find(
        f"./identification/miscellaneous/miscellaneous-field[@name='{FIELD}']"
    )
    if numbered:
        if field is not None:
            raise ValueError("Input already has original-clef information")
        missing_ident = root.find("identification") is None
        ident = identification(root)
        misc = ident.find("miscellaneous")
        created = misc is None
        if created:
            misc = ET.SubElement(ident, "miscellaneous")
        saved = []
        for address, clef in clefs(root):
            if clef.findtext("sign") not in {"G", "F", "C"}:
                continue
            saved.append([address, compact(clef)])
            for el in list(clef):
                clef.remove(el)
            ET.SubElement(clef, "sign").text = "jianpu"
        # 记住本次创建的容器。_Track containers created during this conversion.
        # 回读时只清理其中的空节点，保留原元数据。_Remove only those left empty on import to preserve existing metadata.
        metadata = {"created": created, "clefs": saved}
        if missing_ident:
            metadata["created_identification"] = True
        ET.SubElement(misc, "miscellaneous-field", name=FIELD).text = json.dumps(
            metadata, ensure_ascii=False, separators=(",", ":")
        )
    else:
        if field is None:
            raise ValueError("Source clefs are required for restoring this edition")
        saved = json.loads(field.text)
        remaining = {tuple(k): v for k, v in saved["clefs"]}
        for address, clef in clefs(root):
            if address not in remaining:
                if clef.findtext("sign") == "jianpu":
                    raise ValueError(f"Unmapped numbered clef at {address}")
                continue
            if clef.findtext("sign") != "jianpu":
                raise ValueError(f"Clef changed at {address}")
            original = ET.fromstring(remaining.pop(address))
            for el in list(clef):
                clef.remove(el)
            clef.extend(list(original))
        if remaining:
            raise ValueError("A referenced part or clef-bearing measure was removed")
        ident = root.find("identification")
        misc = ident.find("miscellaneous")
        misc.remove(field)
        if saved["created"] and not len(misc):
            ident.remove(misc)
        if saved.get("created_identification") and not len(ident):
            root.remove(ident)
    ET.indent(tree, space="  ")
    tree.write(output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["numbered", "staff"])
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    convert(a.source, a.output, a.mode == "numbered")
