# Uplift

**Open-source upscaling and frame generation manager for Steam games on Linux — picked per game, applied in one click, undone in one click.**

[![License: MIT](https://img.shields.io/github/license/ludoviciphilip/uplift)](LICENSE)
[![Platform: Linux](https://img.shields.io/badge/platform-linux-informational)](#install)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)

[Português](README.pt-BR.md) · [Features](#features) · [Install](#install) · [Usage](#use) · [Alternatives](#alternatives--comparison)

![Uplift window](docs/screenshot-gui.png)

Uplift reads your Steam library, inspects every installed game (engine, graphics API, bundled upscalers, anti-cheat) and sets up the best upscaling path that game supports — DLSS/FSR/XeSS swaps via OptiScaler, Unreal Engine's own TSR/TAAU, or gamescope's FSR/NIS, plus optional lsfg-vk frame generation, on any distro with Proton:

## Features

| The game has… | Uplift does | Quality |
|---|---|---|
| DLSS, XeSS or FSR 2/3 | Installs **[OptiScaler](https://github.com/optiscaler/OptiScaler)** and swaps it for **FSR 3.1** (works on any GPU) | Real temporal upscaling |
| AMD's **FSR 3/2 plugin for Unreal** in the build, switched off | Turns the plugin on through `Engine.ini` (`r.FidelityFX.FSR3.*`) at the ratio you pick | Real temporal upscaling |
| Unreal Engine 4/5, no upscaler at all | Enables the engine's own **TAAU (UE4) / TSR (UE5)**, with the rejection filter tuned for low ratios | Temporal — close to FSR 2 |
| Nothing | **gamescope + SGSR 1 / FSR 1 / NIS**, or the **MAKO Scaler** Vulkan layer, at the resolution you pick | Spatial |
| Nothing, but its own menu has a render scale | Says so: the game's own scale + its own TAA beats anything we can bolt on | Temporal (the engine's) |
| Any of the above | Optional **vkBasalt CAS** sharpening, frame generation (**lsfg-vk** or **MAKO FG**), GameMode, MangoHud | |

### Why not "FSR 2/3 in every game"?

FSR 1, NIS and SGSR 1 are *spatial*: a finished frame goes in, a bigger one comes out, so they work
anywhere. FSR 2/3 are *temporal* — AMD's own docs require per-pixel motion vectors, the depth buffer
and sub-pixel jitter injected into the camera, all of which exist only inside the game's renderer.
That's why [gamescope can't do it](https://github.com/ValveSoftware/gamescope/issues/615) and why
OptiScaler needs a game that already ships a temporal upscaler to intercept. What Uplift can do is
make sure you get the *best path that game actually supports* — and frame generation, which only
needs two finished frames, really does work in anything.

### Optimize

**Optimize** picks the settings for you, from three things — in increasing order of how much they
deserve to be trusted:

1. **What the GPU can do**, read from Vulkan rather than guessed from its marketing name: FP16
   arithmetic, packed int8 dot product (so XeSS is only suggested where it isn't a trap), VRAM,
   discrete or integrated.
2. **A coarse starting point.** Hardware does not tell you frame rates, so this part is openly a
   guess: a render-pixel budget per capability class, picked for the goal you chose.
3. **What you actually measured.** With `Measure` on, MangoHud logs the frame times of your session
   per game *and per setting*; the next Optimize reads them and replaces the guess with your own
   numbers ("45 fps average, 31 fps 1% low → about 60 fps at Balanced").

Goals are intents, not presets: *image quality*, *balanced*, *performance / lowest latency*, and
*60 fps at the best quality*, which is allowed to spend frame generation on resolution — the GPU
then only has to render half the frames, so the same 60 fps buys a prettier step. Games with
anti-cheat never get frame generation suggested: that is where latency is most likely to matter.
Optimize only fills the fields in; you review and press Apply. Every choice comes with the reason
behind it, including "I have no measurement yet, so this is an estimate".

```bash
uplift optimize "elden ring" --target fps60      # show the choice and why
uplift optimize "elden ring" --target fps60 --apply
```

Caveat worth knowing: MangoHud writes no log with its overlay off, so measuring means the overlay is
on screen. Turn `Measure` off to play without it — Optimize then stays in estimate mode.

It also writes the Steam **launch options** for you: Steam keeps them in a file it rewrites while running, so Uplift closes Steam, saves them and reopens it. Your own launch options are kept (env vars, wrappers, game arguments) and common mistakes are fixed (`%%command`, `gamemode` instead of `gamemoderun`).

Everything is recorded and **reversible**: files Uplift adds are removed, files it replaces are backed up, `Engine.ini` keys get their previous values back, and the launch options return to exactly what they were.

## Install

```bash
git clone https://github.com/ludoviciphilip/uplift
cd uplift && ./install.sh
```

Needs Python 3.10+.

`./install.sh` offers to install the tools Uplift drives (gamescope, MangoHud, GameMode, vkBasalt, lsfg-vk, GTK/Textual) with your distro's package manager — Arch (+AUR via paru/yay), Debian/Ubuntu, Fedora, openSUSE. `--deps` installs without asking, `--no-deps` skips. **Lossless Scaling** (needed by lsfg-vk) is a paid Steam app: install it and pick the `lsfg-vk` beta branch.

## Use

- `uplift` — window: pick a game, adjust, **Apply** / **Undo**
- `uplift --tui` — the same in the terminal (`a` apply, `u` undo, `/` search)
- Command line, for scripts:

```bash
uplift list                                   # library + recommendation per game
uplift show "escape the backrooms"            # detection + plan
uplift plan 374320 --method gamescope-sgsr --quality quality --lsfg x2-perf  # dry run
uplift plan 374320 --quality performance-plus     # 42% per axis (x2.4), between Performance and Ultra
uplift plan 374320 --scale 45                      # any render scale, 33-100% per axis
uplift apply 374320 --lsfg x2-perf --fg-backend mako -y   # apply (restarts Steam if it's open)
uplift undo 374320 -y
uplift doctor                                 # tools, monitors, GPU
```

## Notes

- **OptiScaler path is experimental**: tested end-to-end on a synthetic library (install → re-apply → byte-identical undo), not yet on many real DLSS/FSR2 games. Reports welcome!
- **Anti-cheat** (EasyAntiCheat, BattlEye…): Uplift never drops DLLs into those games.
- **OptiScaler on NVIDIA GTX** with DLSS-only games is experimental (GPU spoofing + fakenvapi). Games with FSR 2/XeSS inputs work without it.
- **Unreal**: run the game once so it creates its config folder. OptiScaler is *not* recommended for Unreal games unless they ship XeSS — upstream only supports that input path there, so Uplift warns and points at the Unreal methods instead.
- **gamescope SGSR 1** needs a recent build; Uplift parses `gamescope --help` and greys the option out when your build lacks the `sgsr` filter.
- **[MAKO Renderer](https://github.com/eugeniosegala/MAKO)** (optional, install from its releases) is an alternative to both: its scaler and frame generator are a Vulkan layer, so no compositor is involved and `Lossless.dll` isn't required. Uplift drives it per game with `MAKO_ENV=1` + `mako-launch`, no TOML editing. It's AMD/RADV-first; NVIDIA is community-tested.
- **Frame generation**: `--fg-backend auto` uses lsfg-vk when Lossless Scaling is installed, otherwise MAKO FG. Uplift caps the game at refresh ÷ multiplier (`DXVK_FRAME_RATE`/`VKD3D_FRAME_RATE`, or `MAKO_BASE_FPS_CAP`) so generated frames land on the display's refresh.
- Uplift doesn't redistribute OptiScaler; it downloads the official release from GitHub.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Builds a fake Steam library (Unreal 4 game, UE5 game with AMD's FSR3 plugin shipped-but-off, DLSS+FSR2 game, DX11 game, anti-cheat game), applies, re-applies and undoes, and checks every file is byte-identical afterwards.

## Alternatives / comparison

- **vs. installing [OptiScaler](https://github.com/optiscaler/OptiScaler) by hand**: Uplift detects per game whether it can swap DLSS/FSR2/XeSS for FSR 3.1 and does the file copy + config for you, with one-click undo (OptiScaler itself does the actual upscaling work; Uplift automates setting it up).
- **vs. [Lossless Scaling](https://store.steampowered.com/app/993090/Lossless_Scaling/)'s own frame generation**: Uplift drives [lsfg-vk](https://github.com/PancakeTAS/lsfg-vk), an open-source Vulkan layer that brings Lossless Scaling's frame generation to native Linux/Proton games, and caps the game's frame rate so generated frames land on your display's refresh rate. Lossless Scaling itself is still required (it ships the frame-generation DLL that lsfg-vk loads).
- **vs. [MAKO Renderer](https://github.com/eugeniosegala/MAKO) on its own**: MAKO is a Vulkan layer for scaling and frame generation (and needs no Lossless Scaling for its own models). Uplift installs it on request (`./install.sh --mako`) and configures it per game from your library view, through `MAKO_ENV=1` and `mako-launch`, instead of you creating profiles and matching processes by hand.
- **vs. manually editing `Engine.ini` or Steam launch options**: Uplift finds the right keys/flags for Unreal TSR/TAAU, AMD's FSR plugin (`r.FidelityFX.FSR3.*` in two sections, with the quality-mode mapping) and gamescope, writes them safely (Steam's launch-options file gets rewritten while Steam runs, so Uplift closes/saves/reopens it for you), and reverts everything with `uplift undo`.

### Trademark notice

NVIDIA DLSS, AMD FSR and Intel XeSS are trademarks of their respective owners. Lossless Scaling is a trademark of its developer/publisher, THS. Unreal Engine is a trademark of Epic Games. Uplift is an independent, open-source project and is not affiliated with, sponsored by, or endorsed by NVIDIA, AMD, Intel, THS, Epic Games, or Valve.

## License

MIT
