"""End-to-end test on a fake Steam tree: apply → check files/launch options → undo → identical.

Run:  python3 -m unittest discover -s tests -v
Uses the real OptiScaler release (downloaded once into ~/.cache/uplift).
"""
import hashlib
import os
import shutil
import struct
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TMP = Path(tempfile.mkdtemp(prefix="uplift-test-"))
os.environ.update({
    "UPLIFT_TEST": "1",
    "UPLIFT_STEAM_ROOT": str(TMP / "Steam"),
    "XDG_DATA_HOME": str(TMP / "data"),
    "XDG_CONFIG_HOME": str(TMP / "config"),
    "XDG_CACHE_HOME": os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache")),
    "UPLIFT_LANG": "en",
})

from uplift import core, detect, optimize, steam, system, vdf  # noqa: E402
from uplift.library import Library  # noqa: E402


def pe_exe(path: Path, imports: list[str], extra: bytes = b""):
    """Smallest PE32+ that our import parser understands."""
    path.parent.mkdir(parents=True, exist_ok=True)
    sec_rva, sec_raw = 0x1000, 0x200
    names_off = 20 * (len(imports) + 1)
    blob = bytearray()
    strings = bytearray()
    for i, n in enumerate(imports):
        blob += struct.pack("<IIIII", 0, 0, 0, sec_rva + names_off + len(strings), 0)
        strings += n.encode() + b"\0"
    blob += b"\0" * 20 + strings
    opt = bytearray(240)
    struct.pack_into("<H", opt, 0, 0x20B)                  # PE32+
    struct.pack_into("<II", opt, 112 + 8, sec_rva, len(blob))  # import directory
    hdr = b"PE\0\0" + struct.pack("<HHIIIHH", 0x8664, 1, 0, 0, 0, len(opt), 0x22)
    sec = b".idata\0\0" + struct.pack("<IIIIIIHHI", len(blob), sec_rva, len(blob), sec_raw, 0, 0, 0, 0, 0)
    mz = bytearray(0x40)
    mz[:2] = b"MZ"
    struct.pack_into("<I", mz, 0x3C, 0x40)
    head = bytes(mz) + hdr + bytes(opt) + sec
    data = head + b"\0" * (sec_raw - len(head)) + bytes(blob) + extra
    path.write_bytes(data)


def acf(lib: Path, appid: str, name: str, installdir: str):
    (lib / f"appmanifest_{appid}.acf").write_text(vdf.dumps({"AppState": {
        "appid": appid, "name": name, "installdir": installdir, "SizeOnDisk": "1"}}))


def tree_hash(p: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(p.rglob("*")):
        h.update(str(f.relative_to(p)).encode())
        if f.is_file():
            h.update(f.read_bytes())
    return h.hexdigest()


class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = TMP / "Steam"
        sa = s / "steamapps"
        (sa / "common").mkdir(parents=True)
        (s / "config").mkdir()
        (s / "userdata" / "12345" / "config").mkdir(parents=True)
        (s / "config" / "loginusers.vdf").write_text(vdf.dumps({"users": {str(76561197960265728 + 12345): {
            "AccountName": "t", "MostRecent": "1", "Timestamp": "1"}}}))
        (sa / "libraryfolders.vdf").write_text(vdf.dumps({"libraryfolders": {"0": {"path": str(s)}}}))
        # Unreal 4 game, already run once (config exists)
        acf(sa, "100", "Unreal Game", "UnrealGame")
        pe_exe(sa / "common/UnrealGame/MyProj/Binaries/Win64/MyProj-Win64-Shipping.exe", ["kernel32.dll", "d3d12.dll"],
               "++UE4+Release-4.27".encode("utf-16-le"))
        (sa / "common/UnrealGame/Engine/Binaries").mkdir(parents=True)
        cfg = sa / "compatdata/100/pfx/drive_c/users/steamuser/AppData/Local/MyProj/Saved/Config/WindowsNoEditor"
        cfg.mkdir(parents=True)
        (cfg / "Engine.ini").write_text("[Core.System]\r\nPaths=../../../Engine/Content\r\n\r\n[SystemSettings]\r\nr.ScreenPercentage=100\r\nfoo=1\r\n")
        # DX12 game with DLSS + FSR2
        acf(sa, "200", "Upscaler Game", "UpGame")
        pe_exe(sa / "common/UpGame/bin/UpGame.exe", ["d3d12.dll", "dxgi.dll"])
        (sa / "common/UpGame/bin/nvngx_dlss.dll").write_bytes(b"x")
        (sa / "common/UpGame/bin/ffx_fsr2_api_x64.dll").write_bytes(b"y")
        (sa / "compatdata/200/pfx").mkdir(parents=True)
        # Plain DX11 game with a broken launch option
        acf(sa, "300", "Plain Game", "Plain")
        pe_exe(sa / "common/Plain/Plain.exe", ["d3d11.dll"])
        # Anti-cheat game with DLSS
        acf(sa, "400", "Protected Game", "Prot")
        pe_exe(sa / "common/Prot/Prot.exe", ["d3d12.dll"])
        (sa / "common/Prot/nvngx_dlss.dll").write_bytes(b"x")
        (sa / "common/Prot/EasyAntiCheat").mkdir()
        # Unreal 5 game that ships AMD's FSR3 plugin but hides it (no menu entry)
        acf(sa, "500", "UE5 Game", "UE5Game")
        pe_exe(sa / "common/UE5Game/MyProj/Binaries/Win64/MyProj-Win64-Shipping.exe", ["d3d12.dll"],
               "++UE5+Release-5.3".encode("utf-16-le"))
        (sa / "common/UE5Game/Engine/Binaries").mkdir(parents=True)
        plug = sa / "common/UE5Game/MyProj/Plugins/Marketplace/FSR3/Content"
        plug.mkdir(parents=True)
        (plug / "dummy.uasset").write_bytes(b"z")
        cfg5 = sa / "compatdata/500/pfx/drive_c/users/steamuser/AppData/Local/MyProj/Saved/Config/Windows"
        cfg5.mkdir(parents=True)
        (cfg5 / "Engine.ini").write_text("[SystemSettings]\r\nr.ScreenPercentage=100\r\n")
        # a tool that must be hidden
        acf(sa, "1493710", "Proton Experimental", "Proton - Experimental")
        (sa / "common/Proton - Experimental").mkdir()

        (s / "userdata/12345/config/localconfig.vdf").write_text(vdf.dumps({"UserLocalConfigStore": {"Software": {"Valve": {"Steam": {"apps": {"999": {"LastPlayed": "1"}}}}}}}))
        steam.set_launch_options(steam.find_steam(), {"300": "gamemode %%command", "100": "MANGOHUD=1 %command% -dx12"})
        cls.root = steam.find_steam()
        cls.before = {d: tree_hash(sa / "common" / d) for d in ("UnrealGame", "UpGame", "Plain", "UE5Game")}
        cls.ini_before = (cfg / "Engine.ini").read_bytes()
        cls.cfg = cfg
        cls.cfg5 = cfg5
        cls.ini5_before = (cfg5 / "Engine.ini").read_bytes()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TMP, ignore_errors=True)

    def test_1_detect(self):
        lib = Library()
        lib.load()
        names = {e.appid: e for e in lib.entries}
        self.assertNotIn("1493710", names)
        u = names["100"]
        self.assertEqual(u.info.engine, "unreal4")
        self.assertEqual(u.info.ue_project, "MyProj")
        self.assertEqual(u.recommended, "unreal")
        up = names["200"]
        self.assertEqual(set(up.info.upscalers), {"DLSS", "FSR2"})
        self.assertIn("DX12", up.info.apis)
        self.assertEqual(up.recommended, "optiscaler")
        self.assertEqual(names["300"].info.apis, ["DX11"])
        self.assertEqual(names["400"].info.anticheat, ["EasyAntiCheat"])
        self.assertNotEqual(names["400"].recommended, "optiscaler")

    def test_2_compose(self):
        p = core.Plan("1", "x", "off", core.Settings(gamemode=True, mangohud=False))
        p.env = {"LSFGVK_PROFILE": "uplift-x2"}
        p.wrappers = [["gamemoderun"]]
        p.dll_overrides = {"dxgi": "n,b"}
        self.assertEqual(core.compose('WINEDLLOVERRIDES="d3d9=n,b" FOO=1 mangohud %command% -fs', p),
                         "FOO=1 LSFGVK_PROFILE=uplift-x2 WINEDLLOVERRIDES=d3d9=n,b;dxgi=n,b gamemoderun %command% -fs"
                         .replace("d3d9=n,b;dxgi=n,b", '"d3d9=n,b;dxgi=n,b"'))
        self.assertEqual(core.compose("-novid", p),
                         "LSFGVK_PROFILE=uplift-x2 WINEDLLOVERRIDES=dxgi=n,b gamemoderun %command% -novid")
        self.assertEqual(core.normalize("gamemode %%command")[0], "gamemoderun %command%")

    def test_3_apply_undo(self):
        lib = Library()
        lib.load()
        lib.tools.lsfg = True
        lib.tools.lsfg_dll = TMP / "lsfg-vk.dll"
        plans = []
        for appid, extra in (("100", {}), ("200", {"quality": "balanced"}), ("300", {"lsfg": "x2-perf", "method": "off"})):
            e = lib.get(appid)
            s = e.settings(lib.tools)
            for k, v in extra.items():
                setattr(s, k, v)
            plans.append(lib.plan(e, s))
        core.apply(self.root, plans, log=lambda *_: None)

        ini = (self.cfg / "Engine.ini").read_text()
        self.assertIn("r.ScreenPercentage=67", ini)
        self.assertIn("r.TemporalAA.Upsampling=1", ini)
        self.assertIn("foo=1", ini)
        self.assertEqual(ini.count("r.ScreenPercentage"), 1)
        bin_ = self.root.steamapps / "common/UpGame/bin"
        self.assertTrue((bin_ / "dxgi.dll").exists())
        self.assertTrue((bin_ / "OptiScaler.ini").exists())
        oi = (bin_ / "OptiScaler.ini").read_text()
        self.assertIn("Dx12Upscaler=fsr31", oi)
        self.assertIn("Dxgi=false", oi)            # has FSR2 inputs → no spoofing needed
        self.assertIn("UpscaleRatioOverrideValue=1.700", oi)
        lo = {a: steam.get_launch_options(self.root, a) for a in ("100", "200", "300")}
        self.assertIn("mangohud %command% -dx12", lo["100"])
        # frametime logging rides along by default, so Optimize has evidence to use later
        self.assertIn("MANGOHUD_CONFIG=output_folder=", lo["100"])
        self.assertIn("WINEDLLOVERRIDES=dxgi=n,b", lo["200"])
        self.assertTrue(lo["300"].startswith("LSFGVK_PROFILE=uplift-x2-perf DXVK_FRAME_RATE="))
        self.assertIn("gamemoderun %command%", lo["300"])
        conf = (TMP / "config/lsfg-vk/conf.toml").read_text()
        self.assertIn('name = "uplift-x2-perf"', conf)

        # applying again must not stack anything
        core.apply(self.root, plans, log=lambda *_: None)
        self.assertEqual(steam.get_launch_options(self.root, "100"), lo["100"])
        self.assertEqual((self.cfg / "Engine.ini").read_text().count("r.ScreenPercentage"), 1)

        core.undo(self.root, ["100", "200", "300"], log=lambda *_: None)
        self.assertEqual((self.cfg / "Engine.ini").read_bytes(), self.ini_before)
        for d, h in self.before.items():
            self.assertEqual(tree_hash(self.root.steamapps / "common" / d), h, d)
        self.assertEqual(steam.get_launch_options(self.root, "100"), "MANGOHUD=1 %command% -dx12")
        self.assertEqual(steam.get_launch_options(self.root, "300"), "gamemode %%command")
        self.assertEqual(core.load_state(), {})

    def test_3b_gamescope_nvidia(self):
        lib = Library()
        lib.load()
        lib.tools.gamescope = True
        lib.tools.nvidia = True
        e = lib.get("300")
        s = e.settings(lib.tools)
        s.method, s.quality, s.monitor = "gamescope-fsr", "quality", ""
        from uplift import system as sysm
        sysm.monitors.cache_clear()
        sysm.monitors.__wrapped__  # noqa: B018
        p = lib.plan(e, s)
        self.assertEqual(p.env.get("ENABLE_GAMESCOPE_WSI"), "0")
        self.assertIn("ENABLE_GAMESCOPE_WSI=0", p.launch_options)
        gs = p.wrappers[-1]
        W, H = int(gs[gs.index("-W") + 1]), int(gs[gs.index("-H") + 1])
        w, h = int(gs[gs.index("-w") + 1]), int(gs[gs.index("-h") + 1])
        self.assertEqual((w, h), (round(W / 1.5 / 2) * 2, round(H / 1.5 / 2) * 2))
        lib.tools.nvidia = False
        self.assertNotIn("ENABLE_GAMESCOPE_WSI", lib.plan(e, s).env)

    def test_3c_gamescope_sgsr(self):
        lib = Library()
        lib.load()
        lib.tools.gamescope = True
        lib.tools.gamescope_filters = ("linear", "nearest", "fsr", "nis", "pixel", "sgsr")
        e = lib.get("300")
        s = e.settings(lib.tools)
        s.method, s.monitor = "gamescope-sgsr", ""
        p = lib.plan(e, s)
        gs = p.wrappers[-1]
        self.assertEqual(gs[gs.index("-F") + 1], "sgsr")
        self.assertIn("--sharpness", gs)
        # the chosen monitor is passed on (only the DRM backend uses it, but it costs nothing)
        self.assertEqual(gs[gs.index("-O") + 1], system.best_monitor().name)
        # and with a second display, say that the compositor picks the output, not gamescope
        two = (system.best_monitor(), system.Monitor("X-2", 1920, 1080, 60.0))
        with mock.patch.object(system, "monitors", lambda: two):
            self.assertIn("warn_gamescope_output", [st.text for st in lib.plan(e, s).steps])
        self.assertEqual(e.recommended, "gamescope-sgsr")
        # an older build without the filter must say so instead of launching something broken
        lib.tools.gamescope_filters = ("linear", "nearest", "fsr", "nis")
        self.assertEqual(lib.plan(e, s).blocked, "gamescope_filter")
        self.assertEqual(core.recommend(e.info, lib.tools), "gamescope-fsr")

    def test_3d_mako(self):
        lib = Library()
        lib.load()
        lib.tools.mako, lib.tools.mako_bin = True, TMP / "mako-launch"
        lib.tools.gamescope, lib.tools.lsfg, lib.tools.lsfg_dll = False, False, None
        e = lib.get("300")
        s = e.settings(lib.tools)
        s.method, s.quality, s.monitor, s.lsfg = "mako", "quality", "", "x2"
        p = lib.plan(e, s)
        self.assertEqual(p.env["MAKO_SCALING_METHOD"], "mako")
        self.assertEqual(p.env["MAKO_SCALING_FACTOR"], "1.50")
        self.assertEqual(p.env["MAKO_SCALING_ENABLED"], "1")
        # frame generation on the same layer, not lsfg-vk chained behind it
        self.assertEqual(p.env["MAKO_FRAME_GENERATION_ENABLED"], "1")
        self.assertEqual(p.env["MAKO_MULTIPLIER"], "2")
        self.assertNotIn("LSFGVK_PROFILE", p.env)
        self.assertEqual([w for w in p.wrappers if "mako-launch" in w[0]], [[str(TMP / "mako-launch")]])
        self.assertIn("MAKO_ENV=1", p.launch_options)
        self.assertEqual(core.recommend(e.info, lib.tools), "mako")
        # frame generation through MAKO while gamescope does the upscale: both wrappers, in order
        lib.tools.gamescope, lib.tools.gamescope_filters = True, ("linear", "fsr", "nis")
        s.method, s.fg_backend = "gamescope-fsr", "mako"
        opts = lib.plan(e, s).launch_options
        self.assertLess(opts.index("gamescope"), opts.index("mako-launch"))
        self.assertLess(opts.index("mako-launch"), opts.index("%command%"))

    def test_3e_unreal_fsr_plugin(self):
        lib = Library()
        lib.load()
        e = lib.get("500")
        self.assertEqual(e.info.engine, "unreal5")
        self.assertEqual(e.info.ue_plugins, ["FSR3"])
        self.assertEqual(e.recommended, "unreal-fsr")
        s = e.settings(lib.tools)
        s.method, s.quality = "unreal-fsr", "balanced"
        core.apply(self.root, [lib.plan(e, s)], log=lambda *_: None)
        ini = (self.cfg5 / "Engine.ini").read_text()
        self.assertIn("r.FidelityFX.FSR3.Enabled=1", ini)
        self.assertIn("r.FidelityFX.FSR3.QualityMode=2", ini)      # balanced → 1.7×
        self.assertIn("r.FidelityFX.FI.Enabled=0", ini)
        self.assertIn("r.AntiAliasingMethod=4", ini)
        self.assertIn("[/Script/FFXFSR3Settings.FFXFSR3Settings]", ini)
        self.assertIn("r.FidelityFX.FSR3.Enabled=True", ini)
        self.assertIn("r.ScreenPercentage=100", ini)               # left alone: the plugin owns the ratio
        core.apply(self.root, [lib.plan(e, s)], log=lambda *_: None)   # idempotent
        self.assertEqual((self.cfg5 / "Engine.ini").read_text().count("r.FidelityFX.FSR3.QualityMode"), 2)
        core.undo(self.root, ["500"], log=lambda *_: None)
        self.assertEqual((self.cfg5 / "Engine.ini").read_bytes(), self.ini5_before)
        self.assertEqual(tree_hash(self.root.steamapps / "common/UE5Game"), self.before["UE5Game"])

    def test_3f_optiscaler_unreal_guard(self):
        # a UE game whose only input is FSR2: OptiScaler's UE path doesn't work, so don't suggest it
        info = detect.Info(platform="windows", engine="unreal5", upscalers={"FSR2": []}, ue_plugins=["FSR2"])
        self.assertFalse(core.opti_fits(info))
        lib = Library()
        self.assertEqual(core.recommend(info, lib.tools), "unreal-fsr")
        info.upscalers["XeSS"] = []
        self.assertTrue(core.opti_fits(info))

    def test_3g_measure_and_optimize(self):
        lib = Library()
        lib.load()
        lib.tools.mangohud = True
        lib.tools.lsfg, lib.tools.lsfg_dll = True, TMP / "lsfg-vk.dll"
        e = lib.get("300")
        s = e.settings(lib.tools)
        s.method, s.quality, s.monitor, s.lsfg, s.measure = "off", "quality", "", "off", True
        p = lib.plan(e, s)
        self.assertIn("output_folder=", p.env["MANGOHUD_CONFIG"])
        self.assertEqual(p.env["MANGOHUD"], "1")
        d = Path(p.fps_log["dir"])
        core.apply(self.root, [p], log=lambda *_: None)
        self.assertTrue((d / "uplift.json").exists())          # which settings this log belongs to

        # a MangoHud summary in MangoHud's real shape
        (d / "game_2026-01-01_00-00-00_summary.csv").write_text(
            "0.1% Min FPS,1% Min FPS,97% Percentile FPS,Average FPS,GPU Load\n"
            "28.0,31.0,44.0,45.0,98.6\n")
        perf = optimize.measured("300")
        self.assertIsNotNone(perf)
        self.assertEqual((round(perf.avg_fps), round(perf.low1_fps)), (45, 31))
        self.assertGreater(perf.mpix, 0)                        # read back from uplift.json

        # with evidence, the optimizer must say it measured, and aim at the real numbers
        mon = system.Monitor("T", 3840, 2160, 60.0)
        caps = optimize.Caps(gpu="test", vram_mb=8192, fp16=False, dp4a=True, source="test")
        ch = optimize.optimize(e.info, lib.tools, mon, "balanced", s, "300", caps, perf)
        self.assertIn("why_measured", [k for k, _ in ch.reasons])
        self.assertGreater(ch.estimated_fps, 0)
        # performance target never turns frame generation on; the 60 fps target may
        off = optimize.optimize(e.info, lib.tools, mon, "performance", s, "300", caps, perf)
        self.assertEqual(off.settings.lsfg, "off")
        f60 = optimize.optimize(e.info, lib.tools, mon, "fps60", s, "300", caps, perf)
        self.assertIn(f60.settings.lsfg, ("x2", "x3"))
        # anti-cheat games keep it off whatever the target says
        prot = lib.get("400")
        guard = optimize.optimize(prot.info, lib.tools, mon, "fps60", s, "400", caps, perf)
        self.assertEqual(guard.settings.lsfg, "off")
        self.assertIn("why_fg_anticheat", [k for k, _ in guard.reasons])
        core.undo(self.root, ["300"], log=lambda *_: None)

    def test_3i_review(self):
        mon = system.Monitor("T", 2560, 1440, 60.0)
        d = optimize.FPS_DIR / "900" / "fp"
        optimize.write_meta(d, {"mpix": 2.0, "cap": 0, "quality": "balanced", "lsfg": "off"})

        def log(avg, low):
            (d / "x_summary.csv").write_text("1% Min FPS,Average FPS\n" f"{low},{avg}\n")

        log(95, 85)                                  # lots of room
        r = optimize.review("900", mon)
        self.assertEqual((r.kind, r.suggest), ("headroom", "quality"))
        log(45, 30)                                  # missed the target
        r = optimize.review("900", mon)
        self.assertEqual((r.kind, r.suggest), ("short", "performance"))
        log(62, 58)                                  # on target
        self.assertEqual(optimize.review("900", mon).kind, "ok")
        # a run riding its frame cap proves a floor, never headroom
        optimize.write_meta(d, {"mpix": 2.0, "cap": 30, "quality": "balanced", "lsfg": "x2"})
        log(30, 29)
        r = optimize.review("900", mon)
        self.assertEqual((r.kind, r.target), ("held_cap", 30))
        self.assertIn("rev_held_cap", optimize.review_text(r)[0])
        shutil.rmtree(optimize.FPS_DIR / "900", ignore_errors=True)

    def test_3j_performance_plus_and_custom_scale(self):
        lib = Library()
        lib.load()
        lib.tools.gamescope, lib.tools.gamescope_filters = True, ("linear", "fsr", "nis", "sgsr")
        mon = system.Monitor("T", 3840, 2160, 60.0)
        e = lib.get("300")
        s = e.settings(lib.tools)
        s.method, s.monitor = "gamescope-fsr", ""
        with mock.patch.object(core, "_monitor", lambda _s: mon):
            s.quality = "performance-plus"                       # x2.4: 1600x900 at 4K
            gs = lib.plan(e, s).wrappers[-1]
            self.assertEqual((gs[gs.index("-w") + 1], gs[gs.index("-h") + 1]), ("1600", "900"))
            s.quality, s.custom_scale = "custom", 42             # 42% per axis
            gs = lib.plan(e, s).wrappers[-1]
            self.assertEqual((gs[gs.index("-w") + 1], gs[gs.index("-h") + 1]), ("1612", "908"))
            s.custom_scale = 5                                   # clamped to 33%
            self.assertAlmostEqual(core.scale_of(s), 0.33)
            # MAKO stops at 2x: it renders at 50% and says so
            lib.tools.mako, lib.tools.mako_bin = True, TMP / "mako-launch"
            s.method, s.custom_scale = "mako", 40
            p = lib.plan(e, s)
            self.assertEqual(p.env["MAKO_SCALING_FACTOR"], "2.00")
            self.assertIn("warn_mako_factor", [st.text for st in p.steps])
        # OptiScaler takes any ratio
        info = detect.Info(platform="windows", upscalers={"DLSS": [], "FSR2": []})
        s = core.Settings(method="optiscaler", quality="custom", custom_scale=42)
        self.assertEqual(core.optiscaler_ini(info, s, lib.tools)["UpscaleRatio"]["UpscaleRatioOverrideValue"], "2.381")
        s.quality = "performance-plus"
        self.assertEqual(core.optiscaler_ini(info, s, lib.tools)["UpscaleRatio"]["UpscaleRatioOverrideValue"], "2.400")
        # Unreal: TSR/TAAU take the exact percentage; AMD's plugin only has fixed modes → nearest + warning
        u5 = detect.Info(engine="unreal5")
        self.assertEqual(core.unreal_keys(u5, s)["r.ScreenPercentage"], "42")
        self.assertEqual(core.unreal_keys(u5, s)["r.TSR.RejectionAntiAliasingQuality"], "2")
        self.assertEqual(core.ue_fsr_mode(s), 3)
        self.assertEqual(core.ue_fsr_mode(core.Settings(quality="ultra-performance")), 4)
        self.assertEqual(core.ue_fsr_mode(core.Settings(quality="ultra")), 1)
        e5 = lib.get("500")
        s5 = e5.settings(lib.tools)
        s5.method, s5.quality = "unreal-fsr", "performance-plus"
        self.assertIn("warn_fixed_ratio", [st.text for st in lib.plan(e5, s5).steps])
        s5.quality = "performance"
        self.assertNotIn("warn_fixed_ratio", [st.text for st in lib.plan(e5, s5).steps])
        # settings saved with the new fields round-trip
        self.assertEqual(core.Settings.from_dict({"quality": "custom", "custom_scale": 45}).custom_scale, 45)
        self.assertEqual(core.quality_label(core.Settings(quality="custom", custom_scale=45))[-5:], "(45%)")

    def test_3k_review_between_steps(self):
        # a session at a custom 42% or Performance+ sits below the optimizer's cheapest step
        mon = system.Monitor("T", 3840, 2160, 60.0)
        d = optimize.FPS_DIR / "901" / "fp"
        optimize.write_meta(d, {"mpix": 1.4, "cap": 0, "quality": "custom", "scale": 0.42, "lsfg": "off"})
        (d / "x_summary.csv").write_text("1% Min FPS,Average FPS\n" "85,95\n")
        r = optimize.review("901", mon)
        self.assertEqual((r.kind, r.suggest), ("headroom", "performance"))   # the next sharper step
        (d / "x_summary.csv").write_text("1% Min FPS,Average FPS\n" "30,45\n")
        r = optimize.review("901", mon)
        self.assertEqual(r.kind, "short")
        self.assertTrue(r.suggest_fg)                                         # nothing cheaper left
        shutil.rmtree(optimize.FPS_DIR / "901", ignore_errors=True)

    def test_3h_vram_parse(self):
        # vulkaninfo lists host memory as a heap too: only DEVICE_LOCAL heaps are VRAM
        txt = ("memoryHeaps[0]:\n\t\tsize = 8573157376\n\t\tflags: count = 1\n"
               "\t\t\tMEMORY_HEAP_DEVICE_LOCAL_BIT\n"
               "memoryHeaps[1]:\n\t\tsize = 16712384512\n\t\tflags: None\n")
        self.assertEqual(optimize._device_local_mb(txt), 8176)
        self.assertEqual(optimize.Caps(vram_mb=8176, fp16=False).klass, 2)
        self.assertEqual(optimize.Caps(vram_mb=24000, fp16=True).klass, 4)
        self.assertEqual(optimize.Caps(vram_mb=2048, discrete=False).klass, 0)

    def test_4_pe_parser_real_dll(self):
        # sanity on a real Windows binary if Proton is around
        for p in Path.home().glob(".local/share/Steam/steamapps/common/Proton*/files/lib/wine/x86_64-windows/dxgi.dll"):
            self.assertIsInstance(detect.pe_imports(p), list)
            break


if __name__ == "__main__":
    unittest.main(verbosity=2)
