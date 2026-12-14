"""The "Optimize" path: a capability profile, a coarse starting point, then real measurements.

Three honest layers, in order of how much they deserve to be trusted:

1. `caps()` — what the GPU *can do*, read from Vulkan rather than guessed from its marketing name
   (FP16 arithmetic, packed int8 dot product, VRAM, discrete vs integrated).
2. `optimize()` — a coarse starting point. Hardware does not tell you frame rates, so this is openly
   a guess: a render-resolution budget per capability class, adjusted by what the user is asking for.
   It exists to put you in the right neighbourhood, not to be right.
3. `measured()` — frametimes MangoHud logged while you actually played, per game and per setting.
   When they exist they override the guess, because they are the only real evidence in here.
"""
from __future__ import annotations

import csv
import hashlib
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import detect, system

DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "uplift"
FPS_DIR = DATA / "fps"

# What the user is asking for, as an intent — never as a resolution.
#   fps:    frame rate to aim for (0 = the display's refresh)
#   strict: how much headroom to demand over that target (1.3 = want 30% to spare)
#   fg:     off | auto (only to rescue a target we would otherwise miss)
#           | trade (spend frame generation on image quality: the GPU then only carries half)
TARGETS = {
    "quality":     {"fps": 0, "strict": 0.90, "fg": "auto"},
    "balanced":    {"fps": 0, "strict": 1.00, "fg": "auto"},
    "performance": {"fps": 0, "strict": 1.30, "fg": "off"},
    "fps60":       {"fps": 60, "strict": 1.00, "fg": "trade"},
}
FG_OVERHEAD = 1.15      # generating frames costs GPU time too, so the base target isn't exactly half

# Megapixels of *render* resolution each class sustains at ~60 fps in a typical modern game.
# Coarse on purpose — five buckets, no benchmark database, corrected by measurement.
CLASS_MPIX = {0: 0.8, 1: 1.6, 2: 2.8, 3: 5.0, 4: 9.0}


@dataclass
class Caps:
    gpu: str = "unknown"
    driver: str = ""
    discrete: bool = True
    vram_mb: int = 0
    fp16: bool = False          # shaderFloat16: FP16 arithmetic is actually faster
    dp4a: bool = False          # packed int8 dot product: XeSS runs at a sane speed
    source: str = "none"        # vulkaninfo | nvidia-smi | name

    @property
    def klass(self) -> int:
        if not self.discrete:
            return 0 if self.vram_mb < 4000 else 1
        if self.vram_mb >= 20000 and self.fp16:
            return 4
        if self.vram_mb >= 12000 and self.fp16:
            return 3
        if self.fp16 or self.vram_mb >= 8000:
            return 2
        return 1 if self.vram_mb >= 4000 else 0

    def as_dict(self) -> dict:
        return {**self.__dict__, "class": self.klass, "mpix60": CLASS_MPIX[self.klass]}


def _device_local_mb(txt: str) -> int:
    """Biggest DEVICE_LOCAL memory heap, in MiB.

    Every heap in the list has a `size`, including host/system memory, so taking the largest number
    reports a 1070 as a 24 GB card. Only heaps flagged MEMORY_HEAP_DEVICE_LOCAL_BIT are VRAM.
    """
    best = 0
    for block in re.split(r"memoryHeaps\[\d+\]", txt)[1:]:
        block = block[:400]
        mt = re.search(r"size\s*=\s*(\d+)", block)
        if mt and "MEMORY_HEAP_DEVICE_LOCAL_BIT" in block.split("memoryTypes")[0]:
            best = max(best, int(mt.group(1)))
    return best // (1024 * 1024)


def _vulkaninfo() -> str:
    if not shutil.which("vulkaninfo"):
        return ""
    try:
        r = subprocess.run(["vulkaninfo"], capture_output=True, text=True, timeout=20,
                           env={**os.environ, "DISABLE_MANGOHUD": "1", "DISABLE_LSFG": "1"})
        return r.stdout or ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


@lru_cache(maxsize=1)
def caps() -> Caps:
    """GPU capabilities. Read them; don't infer them from the product name."""
    c = Caps(gpu=system.gpu_name())
    txt = _vulkaninfo()
    if txt:
        c.source = "vulkaninfo"
        # vulkaninfo repeats blocks per device/driver; the first GPU block is the one apps get
        mt = re.search(r"deviceName\s*=\s*(.+)", txt)
        if mt:
            c.gpu = mt.group(1).strip()
        mt = re.search(r"driverName\s*=\s*(.+)", txt)
        if mt:
            c.driver = mt.group(1).strip()
        c.discrete = "PHYSICAL_DEVICE_TYPE_DISCRETE_GPU" in txt or "VIRTUAL_GPU" in txt
        c.fp16 = bool(re.search(r"shaderFloat16\s*=\s*true", txt))
        c.dp4a = bool(re.search(r"integerDotProduct4x8BitPacked(Signed|Unsigned)Accelerated\s*=\s*true", txt))
        c.vram_mb = _device_local_mb(txt)
    if not c.vram_mb:
        out = system._run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"])
        if out.strip().split("\n")[0].strip().isdigit():
            c.vram_mb = int(out.strip().split("\n")[0])
            c.source = c.source if txt else "nvidia-smi"
    if not c.vram_mb:
        # last resort: a name-based guess, flagged as such so the UI can say so
        c.source = c.source if txt else "name"
        c.vram_mb = 8000 if re.search(r"\b(10[5-9]0|20[6-9]0|30[5-9]0|40[5-9]0|50[5-9]0|RX *[5-9][0-9]{3})", c.gpu) else 4000
    return c


# ---------------------------------------------------------------- measurements

@dataclass
class Perf:
    avg_fps: float
    low1_fps: float
    samples: int
    mpix: float                 # render megapixels the run was made at
    cap: int                    # frame cap in force during the run (0 = none)
    capped: bool = False        # the run sat at its cap: a floor, not a ceiling
    path: str = ""

    @property
    def usable(self) -> bool:
        return self.samples > 0 and self.avg_fps > 0 and self.mpix > 0


def fingerprint(settings, mon: system.Monitor, mpix: float) -> str:
    """Identifies the configuration a log belongs to, so old logs aren't read as current evidence."""
    key = f"{settings.method}|{settings.quality}|{settings.lsfg}|{settings.fg_backend}|" \
          f"{mon.width}x{mon.height}|{mpix:.3f}"
    return hashlib.sha1(key.encode()).hexdigest()[:10]


def log_dir(appid: str, fp: str) -> Path:
    return FPS_DIR / str(appid) / fp


def mangohud_config(folder: Path, delay: int = 20, duration: int = 180, interval_ms: int = 250) -> str:
    """MangoHud options that make the game log its own frametimes.

    `no_display=1` is deliberately absent: MangoHud writes no log at all with the overlay off
    (verified on 0.8.x), so measuring means the HUD is visible. `autostart_log` skips the first
    seconds, which are shader compilation and loading screens, not gameplay.
    """
    return (f"output_folder={folder},autostart_log={delay},log_duration={duration},"
            f"log_interval={interval_ms}")


def _read_summary(path: Path) -> tuple[float, float] | None:
    """(avg_fps, 1% low) from MangoHud's *_summary.csv."""
    try:
        rows = list(csv.reader(path.read_text(errors="replace").splitlines()))
    except OSError:
        return None
    if len(rows) < 2:
        return None
    head = [h.strip().lower() for h in rows[0]]
    try:
        avg = float(rows[1][head.index("average fps")])
        low = float(rows[1][head.index("1% min fps")])
    except (ValueError, IndexError):
        return None
    return avg, low


def _read_samples(path: Path) -> tuple[float, float, int] | None:
    """(avg_fps, 1% low, n) from the per-sample CSV: 2 metadata lines, then a header, then rows."""
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return None
    idx = next((i for i, l in enumerate(lines) if l.lower().startswith("fps,")), None)
    if idx is None:
        return None
    vals = []
    for row in csv.reader(lines[idx + 1:]):
        try:
            v = float(row[0])
        except (ValueError, IndexError):
            continue
        if v > 0:
            vals.append(v)
    if len(vals) < 5:
        return None
    vals.sort()
    low = vals[max(0, len(vals) // 100)]
    return sum(vals) / len(vals), low, len(vals)


def measured(appid: str, fp: str = "", cap: int = 0, mpix: float = 0.0) -> Perf | None:
    """Newest usable run for this game (optionally only for one configuration)."""
    base = FPS_DIR / str(appid)
    if not base.is_dir():
        return None
    dirs = [base / fp] if fp else sorted((d for d in base.iterdir() if d.is_dir()),
                                         key=lambda d: d.stat().st_mtime, reverse=True)
    for d in dirs:
        if not d.is_dir():
            continue
        meta = _meta(d)
        files = sorted(d.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
        for f in files:
            got = None
            if f.name.endswith("_summary.csv"):
                s = _read_summary(f)
                if s:
                    sample = _read_samples(next((g for g in files if not g.name.endswith("_summary.csv")), f))
                    got = Perf(s[0], s[1], sample[2] if sample else 30, meta.get("mpix", mpix),
                               meta.get("cap", cap), path=str(f))
            else:
                s = _read_samples(f)
                if s:
                    got = Perf(s[0], s[1], s[2], meta.get("mpix", mpix), meta.get("cap", cap), path=str(f))
            if got and got.usable:
                got.capped = bool(got.cap) and got.avg_fps >= got.cap * 0.97
                return got
    return None


def _meta(d: Path) -> dict:
    """The settings a log directory belongs to (written by core when the plan is applied)."""
    try:
        import json
        return json.loads((d / "uplift.json").read_text())
    except (OSError, ValueError):
        return {}


def write_meta(d: Path, data: dict) -> None:
    import json
    d.mkdir(parents=True, exist_ok=True)
    (d / "uplift.json").write_text(json.dumps(data))


@dataclass
class Review:
    """A verdict on a measured run, with the change it suggests."""
    kind: str                   # headroom | short | ok | held_cap
    perf: Perf
    meta: dict = field(default_factory=dict)
    target: int = 60
    suggest: str = ""           # quality step to move to ("" = keep)
    suggest_fg: bool = False


def review_text(r: Review) -> tuple[str, dict]:
    key = "rev_short_fg" if (r.kind == "short" and r.suggest_fg) else "rev_" + r.kind
    return key, {"avg": round(r.perf.avg_fps), "low": round(r.perf.low1_fps), "target": r.target,
                 "suggest": _qlabel(r.suggest) if r.suggest else ""}


def review(appid: str, mon: system.Monitor, allow_fg: bool = True) -> Review | None:
    """Compare the last measured session against the goal it was supposed to hold.

    Reads only what the game logged, so this says nothing until you have played. A run that sat at
    its frame cap is evidence of a floor, never of a ceiling: it can confirm the target was held,
    but it cannot prove there is headroom to spend.
    """
    from . import core
    perf = measured(appid)
    if not perf or not perf.usable:
        return None
    meta = _meta(Path(perf.path).parent) if perf.path else {}
    steps = list(core.OPTIMIZER_QUALITIES)                       # native → cheapest
    now = meta.get("quality", "quality")
    # the scale the session ran at: a custom percentage or one of the manual-only presets sits
    # between the optimizer's steps, so it is compared from the nearest step at or below it
    now_scale = float(meta.get("scale") or core.QUALITY.get(now, core.QUALITY["quality"]))
    if now in steps:
        idx = steps.index(now)
        prettier_i, cheaper_i = idx - 1, idx + 1
    else:
        # between two steps: the one at or above it is the prettier neighbour, the next the cheaper
        idx = max((i for i, q in enumerate(steps) if core.QUALITY[q] >= now_scale - 1e-6), default=0)
        prettier_i, cheaper_i = idx, idx + 1
    target = perf.cap or max(30, round(mon.refresh))

    if perf.capped:
        # it rode its cap: the target held, but the run can't tell us how much was left over
        return Review("held_cap", perf, meta, target,
                      suggest=steps[prettier_i] if prettier_i >= 0 else "")
    if perf.avg_fps < target * 0.92 or perf.low1_fps < target * 0.8:
        nxt = steps[cheaper_i] if cheaper_i < len(steps) else ""
        # nothing cheaper left and no frame generation yet: that's the remaining lever
        return Review("short", perf, meta, target, suggest=nxt,
                      suggest_fg=allow_fg and not nxt and meta.get("lsfg", "off") == "off")
    if perf.avg_fps >= target * 1.08 and prettier_i >= 0:
        # would the prettier step still hold the target? same linear-in-pixels assumption, clamped
        prettier = steps[prettier_i]
        ratio = core.QUALITY[prettier] ** 2 / now_scale ** 2
        if perf.avg_fps / max(0.1, ratio) >= target * 1.02:
            return Review("headroom", perf, meta, target, suggest=prettier)
    return Review("ok", perf, meta, target)


# ---------------------------------------------------------------- the optimizer

@dataclass
class Choice:
    settings: "Any"                        # core.Settings (annotated loosely to avoid a cycle)
    reasons: list = field(default_factory=list)   # [(message id, args)] — why each decision
    estimated_fps: float = 0.0
    measured: Perf | None = None


def _qlabel(q: str) -> str:
    from .i18n import t
    return t("q_" + q)


def _mpix(mon: system.Monitor, scale: float) -> float:
    return (mon.width * scale) * (mon.height * scale) / 1_000_000


def _est_fps(mpix: float, cls: int, perf: Perf | None) -> tuple[float, bool]:
    """(frames per second we expect at this render resolution, did it come from a measurement).

    Scaling a measured frame rate by the pixel ratio assumes the game is GPU-bound and shading cost
    is linear in pixels. That holds well enough between neighbouring quality steps, so the ratio is
    clamped: beyond that the guess would be worse than honest ignorance.
    """
    if perf and perf.usable and not perf.capped:
        ratio = max(0.4, min(2.5, perf.mpix / mpix))
        return perf.avg_fps * ratio, True
    return 60.0 * CLASS_MPIX[cls] / max(0.05, mpix), False


def optimize(info: detect.Info, tools: system.Tools, mon: system.Monitor, target: str = "balanced",
             base=None, appid: str = "", caps_: Caps | None = None, perf: Perf | None = None) -> Choice:
    """Pick settings for this game on this machine. `base` is the user's current Settings."""
    from . import core                      # local: core doesn't depend on the optimizer
    t = TARGETS.get(target, TARGETS["balanced"])
    c = caps_ or caps()
    s = core.Settings.from_dict(vars(base) if base is not None else None)
    ch = Choice(s)
    want_fps = t["fps"] or max(30, round(mon.refresh))
    if perf is None and appid:
        perf = measured(appid)
    ch.measured = perf

    ch.reasons.append(("why_caps", {"gpu": c.gpu, "vram": c.vram_mb // 1024, "cls": c.klass,
                                    "fp16": "sim" if c.fp16 else "não", "dp4a": "sim" if c.dp4a else "não"}))
    if c.source in ("name", "nvidia-smi"):
        ch.reasons.append(("why_caps_guess", {}))

    # 1. the path: whatever this game actually supports, same rule the recommendation uses
    s.method = core.recommend(info, tools, "")
    # XeSS output needs packed int8 to be worth it; without it FSR 3.1 is the better swap
    if s.method == "optiscaler" and not c.dp4a:
        ch.reasons.append(("why_no_xess", {}))

    # 2. render resolution and frame generation, decided together: frame generation isn't only a
    #    rescue for a missed target, it can also be traded for image quality (the "60 fps" goal).
    steps = list(core.OPTIMIZER_QUALITIES)                                   # native → cheapest
    from_log = False

    def fps_of(q: str) -> float:
        nonlocal from_log
        f, logged = _est_fps(_mpix(mon, core.QUALITY[q]), c.klass, perf)
        from_log = from_log or logged
        return f

    def best_for(min_fps: float) -> str:
        # prettiest step that still reaches min_fps; the cheapest one if nothing does.
        # 5% of slack on purpose: the model is coarse, and without it a 1% difference in the
        # estimate would flip a whole quality step.
        return next((q for q in steps if fps_of(q) >= min_fps * 0.95), steps[-1])

    can_fg = (bool(tools.lsfg and tools.lsfg_dll) or tools.mako) and not info.anticheat \
        and "opengl" not in info.notes
    s.lsfg, s.fps_cap = "off", -1
    s.quality = best_for(want_fps * t["strict"])

    if t["fg"] == "trade" and can_fg:
        # the GPU only has to carry half the frames, so the same target buys a prettier step
        with_fg = best_for(want_fps / 2 * FG_OVERHEAD)
        if steps.index(with_fg) < steps.index(s.quality):
            s.quality, s.lsfg = with_fg, "x2"
            ch.reasons.append(("why_fg_trade", {"q": _qlabel(with_fg), "want": want_fps}))
    if s.lsfg == "off" and t["fg"] != "off" and can_fg and fps_of(s.quality) < want_fps * 0.95:
        # even the cheapest step misses the target: generate the difference
        base = fps_of(s.quality)
        s.lsfg = "x3" if 0 < base < want_fps / 2.4 else "x2"
        ch.reasons.append(("why_fg", {"mult": 3 if s.lsfg == "x3" else 2, "est": round(base),
                                      "want": want_fps}))
    elif t["fg"] == "off":
        ch.reasons.append(("why_fg_latency", {}))
    elif info.anticheat and t["fg"] != "off":
        ch.reasons.append(("why_fg_anticheat", {}))

    est = fps_of(s.quality)
    ch.estimated_fps = est
    if from_log and perf:
        ch.reasons.append(("why_measured", {"avg": round(perf.avg_fps), "low": round(perf.low1_fps),
                                            "est": round(est), "q": _qlabel(s.quality)}))
    else:
        ch.reasons.append(("why_estimate", {"est": round(est), "mpix": round(CLASS_MPIX[c.klass], 1)}))
    if perf and perf.capped:
        ch.reasons.append(("why_capped", {"cap": perf.cap}))

    # 4. sharpening: spatial upscalers need it, temporal ones mostly don't
    spatial = s.method.startswith("gamescope-") or s.method in ("wine-fsr", "mako")
    s.sharpness = 0.5 if spatial else 0.3
    s.cas = False
    if spatial and core.scale_of(s) < 0.62:
        ch.reasons.append(("why_sharp", {}))
    s.monitor = mon.name
    s.gamemode = tools.gamemode
    s.measure = True
    return ch
