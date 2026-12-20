"""若渐强或渐弱记号无时点导致漏导小节，则重新导出。_Re-export if an untimed hairpin made Audiveris skip a bar."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import mkdtemp
from zipfile import ZipFile


def recover_wedges(book, command, env, work):
    from optical_input import read_zipped, run_engine

    log = (work / "engine.log").read_text(errors="replace")
    if "WedgeIterators" not in log:
        return None
    failures = {
        (int(page), bar, part)
        for bar, part, page in re.findall(
            r"Error visiting Measure\{#(\d+)P(\d+)\} in \{Page#(\d+)\.", log
        )
    }
    if not failures:
        return None
    folder = Path(mkdtemp(prefix="hairpin-recovery-", dir=work))
    restored = folder / "reexport.omr"
    detached = []
    with ZipFile(book) as archive, ZipFile(restored, "w") as copy:
        for item in archive.infolist():
            raw = read_zipped(archive, item.filename)
            sheet = re.fullmatch(r"sheet#(\d+)/sheet#\1\.xml", item.filename)
            if sheet and any(page == int(sheet[1]) for page, _, _ in failures):
                number = int(sheet[1])
                doc = ET.fromstring(raw)
                for system in doc.findall("page/system"):
                    links = system.find("sig/relations")
                    inters = system.find("sig/inters")
                    if links is None or inters is None:
                        continue
                    remove = set()
                    for part in system.findall("part"):
                        for bar, stack in zip(
                            part.findall("measure"), system.findall("stack")
                        ):
                            key = number, bar.get("id"), part.get("id")
                            if key not in failures:
                                continue
                            timed_slots = {
                                slot.get("id")
                                for slot in stack.findall("slot")
                                if slot.get("time-offset") is not None
                            }
                            timed = {
                                e.find("value").get("chord")
                                for e in bar.findall("voice/slots/entry")
                                if e.findtext("key") in timed_slots
                                and e.find("value") is not None
                                and e.find("value").get("status") == "BEGIN"
                            }
                            chords = set(
                                (
                                    bar.findtext("head-chords", "")
                                    + " "
                                    + bar.findtext("rest-chords", "")
                                ).split()
                            )
                            missing = {
                                r.get("target")
                                for r in links
                                if r.find("chord-wedge") is not None
                                and r.get("source") in chords - timed
                            }
                            if missing:
                                detached.append(
                                    [number, int(part.get("id")), int(bar.get("id"))]
                                )
                                remove.update(missing)
                    for node in list(links):
                        if node.get("source") in remove or node.get("target") in remove:
                            links.remove(node)
                    for node in list(inters):
                        if node.tag == "wedge" and node.get("id") in remove:
                            inters.remove(node)
                raw = ET.tostring(doc, encoding="utf-8", xml_declaration=True)
            copy.writestr(item, raw)
    if not detached:
        return None
    # 直接导出已有识别图，无需重新识谱。_Export the existing recognition graph without rerunning OMR.
    args = command[: command.index("-batch")] + [
        "-batch",
        "-export",
        "-output",
        folder,
        "--",
        restored,
    ]
    run_engine(args, env, folder, 70, "渐强渐弱记号复核")
    candidate = folder / "reexport.mxl"
    return (candidate, detached) if candidate.is_file() else None
