"""从各任务已保存的母谱重建排版，校验通过后再切换当前版本。"""

import argparse
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

from server import read_json, sandbox, write_json
from settings import BUILD, EXPERIMENT, JOBS

sys.path.insert(0, str(EXPERIMENT))
from tonality import GENERATED, load_tonality_catalog, signature

CATALOG = load_tonality_catalog()


@lru_cache(maxsize=None)
def known(job):
    """只有本地装有调性对照表时，才沿编辑历史寻找原谱签名。"""
    if not CATALOG:
        return None
    meta = read_json(job / "request.json")
    if meta.get("parent"):
        return known(JOBS / meta["parent"])
    root = ET.parse(job / "运行/master.musicxml").getroot()
    if root.find(GENERATED) is not None:
        key = signature(root)
        if key in CATALOG:
            return key
    return None


def publish_edition(stage, edition, stamp):
    # 同目录替换软链，查询方每次只能读到一个已完成的排版目录。
    link = stage.with_name("link-" + stamp)
    link.symlink_to(stage.name, target_is_directory=True)
    if edition.is_dir() and not edition.is_symlink():
        # 旧部署可能直接写入实体目录，先保留旧版，以便换链失败时恢复。
        previous = edition.with_name("trial-" + stamp)
        edition.rename(previous)
        try:
            link.replace(edition)
        except OSError:
            previous.rename(edition)
            raise
    else:
        link.replace(edition)


def build(job, force=False):
    saved = read_json(job / "state.json")
    if saved.get("state") != "done":
        return
    edition = job / "排版版本" / BUILD
    if (edition / "state.json").exists() and not force:
        return
    stamp = str(time.time_ns())
    stage = edition.parent / ("build-" + stamp)
    for d in ("输入", "输出", "运行/tmp", "运行/shm"):
        (stage / d).mkdir(parents=True, exist_ok=True, mode=0o700)
    request = read_json(job / "request.json")
    # 母谱已经包含该版修改。沿用旧 edit 会把同一次升降音或时值变更再执行一遍。
    rerun = {k: v for k, v in request.items() if k not in {"edit", "source_id"}}
    rerun["suffix"] = ".musicxml"
    if key := known(job):
        rerun["source_id"] = key
    write_json(stage / "request.json", rerun)
    shutil.copyfile(job / "运行/master.musicxml", stage / "输入/source.musicxml")
    cmd, env = sandbox(stage)
    with (stage / "运行/worker.log").open("w") as log:
        subprocess.run(cmd, stdout=log, stderr=log, env=env, timeout=240, check=True)
    result = read_json(stage / "运行/result.json")
    # 后台重排比首次转换更严格。缺预览或有警告时保留原版及本次诊断目录。
    if (
        result.get("state") != "done"
        or result.get("warnings")
        or not {"page", "staff", "editor", "numbered"} <= set(result.get("files", []))
    ):
        raise ValueError(f"{job.name}: {result}, log {stage}/运行/worker.log")
    # 重排读取 MusicXML，无法重新比较上传的 MIDI。沿用同一母谱的演奏对照数据。
    if "midi" in saved.get("info", {}):
        result["info"]["midi"] = saved["info"]["midi"]
        write_json(stage / "运行/result.json", result)
    write_json(stage / "state.json", result)
    publish_edition(stage, edition, stamp)
    print(job.name, request["name"], len(result["info"]["staffPages"]), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("jobs", nargs="*")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    jobs = (
        [JOBS / j for j in args.jobs]
        if args.jobs
        else [s.parent for s in JOBS.glob("*/state.json")]
    )
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [(job, pool.submit(build, job, args.force)) for job in jobs]
        failed = []
        for job, future in futures:
            try:
                future.result()
            except Exception as e:
                failed.append((job.name, str(e)))
        for job, error in failed:
            print(job, error, flush=True)
        sys.exit(bool(failed))
