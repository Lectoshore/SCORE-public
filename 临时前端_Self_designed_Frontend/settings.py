"""工作台与离线任务共享的路径、接口字段和版本常量。"""

from pathlib import Path

FRONT = Path(__file__).resolve().parent
PROJECT = FRONT.parent
EXPERIMENT = PROJECT / "Transferring_谱互转"

# 原生沙箱使用 /job。Compose 只在中转卷交接当前任务，历史任务由 Web 端保存。
DATA = PROJECT / "临时他人测试存放"
JOBS = DATA / "任务"
EXAMPLES = DATA / "示例"
RUNTIME = DATA / "运行"

# 旧任务可能已经重新排版，优先使用最新的完整版本，最后回退到原始任务。
BUILD = "2026.12.21-2"
PREVIOUS_EDITIONS = (
    "2026.12.21-1",
    "2026.12.20-3",
    "2026.12.20-2",
    "2026.12.20-1",
    "2026.12.18-2",
    "2026.12.18-1",
) + tuple(f"2026.12.10-{n}" for n in range(13, 3, -1))

# 显式白名单防止把示例目录中残留的历史文件当作可下载的内置谱例。
DEMOS = {"key-d-g": "D-G.123"}
MAX_FILE = 8 * 1024 * 1024
MAX_JOBS = 5
MIN_FREE_BYTES = 2 * 1024**3
OPTICAL_TIMEOUT = 960
CONVERSION_TIMEOUT = 240
KEY_CHOICES = frozenset(
    "auto detect Cb Gb Db Ab Eb Bb F C G D A E B F# C# "
    "Abm Ebm Bbm Fm Cm Gm Dm Am Em Bm F#m C#m G#m D#m A#m".split()
)
INSTRUMENT_OCTAVES = {
    "instrument-low": -1,
    "instrument-unison": 0,
    "instrument-high": 1,
}

# 请求的 format 决定可编辑文件名。预览按复用同一母谱的独立成品提供。
FORMATS = {
    "musicxml": ("乐谱.musicxml", "五线谱 MusicXML"),
    "123": ("乐谱.123", "首调简谱 .123"),
    "abc": ("乐谱.abc", "ABC 乐谱"),
    "jianpu": ("简谱.musicxml", "简谱 MusicXML"),
}
PREVIEWS = {
    "staff": "五线谱.pdf",
    "numbered": "首调简谱.svg",
    "page": "五线谱-首页.png",
}
