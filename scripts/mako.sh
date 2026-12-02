#!/usr/bin/env bash
# Install / update / remove MAKO Renderer — optional Vulkan-layer scaling and frame generation.
#   scripts/mako.sh                install or update to the latest MAKO Renderer release
#   scripts/mako.sh --yes          install without asking
#   scripts/mako.sh --arch-pkg     on Arch: install the official .pkg.tar.zst with pacman instead
#   scripts/mako.sh --dry-run      only show what would be downloaded
#   scripts/mako.sh --uninstall    remove it (profiles in ~/.config/mako-render are kept)
#
# MAKO is a separate project (github.com/eugeniosegala/MAKO, GPL-3.0-or-later). Uplift does not
# bundle or redistribute it: this script downloads the official release and runs its own installer.
# MAKO Scaler and MAKO FG need no Lossless Scaling; only its optional LS1/LSFG models do.
set -uo pipefail
REPO=eugeniosegala/MAKO
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/uplift/mako"

say()  { printf '\e[1;36m==>\e[0m %s\n' "$*"; }
warn() { printf '\e[1;33m!\e[0m  %s\n' "$*"; }
die()  { printf '\e[1;31m✗\e[0m  %s\n' "$*" >&2; exit 1; }

MODE=install DRY=0 ARCHPKG=0 YES=0 PURGE=""
for a in "$@"; do case $a in
  --uninstall) MODE=uninstall ;;
  --yes|-y) YES=1 ;;
  --purge-configuration) PURGE=--purge-configuration ;;
  --dry-run|-n) DRY=1 ;;
  --arch-pkg) ARCHPKG=1 ;;
  -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
esac; done

PY=/usr/bin/python3
[[ -x $PY ]] || PY=$(command -v python3 || true)

if [[ $MODE == uninstall ]]; then
  if [[ -x ${MAKO_INSTALL_PREFIX:-$HOME/.local}/bin/mako-installer ]]; then
    MAKO_INSTALLER_ASSUME_YES=1 MAKO_INSTALLER_NO_LAUNCH=1 \
      "${MAKO_INSTALL_PREFIX:-$HOME/.local}/bin/mako-installer" --uninstall $PURGE
  elif pacman -Qq mako-renderer-bin >/dev/null 2>&1; then
    say "Removing the system package (asks for your password)"
    sudo pacman -R --noconfirm mako-renderer-bin
  else
    warn "MAKO Renderer doesn't look installed."
  fi
  echo "Run 'uplift undo <game>' for games you had set to MAKO, so their launch options stop pointing at it."
  exit 0
fi

[[ $(uname -m) == x86_64 ]] || die "MAKO's releases are x86_64 only (this machine: $(uname -m))."
command -v curl >/dev/null || die "curl is needed to download MAKO."
command -v tar  >/dev/null || die "tar is needed to extract MAKO."
[[ -n $PY ]] || die "python3 is needed to read GitHub's release metadata."

say "Looking for the latest MAKO Renderer release"
# Renderer and Decky plugin share the repo: Renderer releases are tagged render-vX.Y.Z
read -r TAG VER NAME URL SHA < <(curl -fsSL -H 'User-Agent: uplift' \
    "https://api.github.com/repos/$REPO/releases?per_page=30" | "$PY" -c '
import json, sys
want = "pkg.tar.zst" if len(sys.argv) > 1 and sys.argv[1] == "1" else "-linux.tar.xz"
for rel in json.load(sys.stdin):
    tag = rel.get("tag_name", "")
    if not tag.startswith("render-v") or rel.get("draft") or rel.get("prerelease"):
        continue
    for a in rel["assets"]:
        if a["name"].endswith(want):
            digest = (a.get("digest") or "").removeprefix("sha256:")
            print(tag, tag.removeprefix("render-v"), a["name"], a["browser_download_url"], digest or "-")
            raise SystemExit
raise SystemExit("no matching asset")' "$ARCHPKG") || die "Could not read the release list (offline? GitHub rate limit?)"

[[ -n ${NAME:-} ]] || die "No suitable asset in the latest MAKO Renderer release."
say "MAKO Renderer $VER — $NAME"
if ((DRY)); then echo "    would download $URL"; exit 0; fi
if ((!YES)) && [[ -t 0 ]]; then
  read -rp "Download it from the official GitHub release and install? [Y/n] " ok
  [[ ${ok,,} =~ ^(n|no|nao|não)$ ]] && { echo "Skipped."; exit 0; }
fi
# we already asked, and its own prompt would open a zenity/kdialog window on a desktop session
export MAKO_INSTALLER_ASSUME_YES=1 MAKO_INSTALLER_NO_LAUNCH=1

mkdir -p "$CACHE"
ARC="$CACHE/$NAME"
if [[ ! -s $ARC ]]; then
  curl -fL --progress-bar -o "$ARC.part" "$URL" || { rm -f "$ARC.part"; die "Download failed."; }
  mv "$ARC.part" "$ARC"
fi
if [[ $SHA != - ]] && command -v sha256sum >/dev/null; then
  got=$(sha256sum "$ARC" | cut -d' ' -f1)
  [[ $got == "$SHA" ]] || { rm -f "$ARC"; die "Checksum mismatch for $NAME — refusing to install."; }
  echo "    sha256 ok"
fi

if ((ARCHPKG)); then
  command -v pacman >/dev/null || die "--arch-pkg needs pacman."
  grep -q '^\[multilib\]' /etc/pacman.conf || warn "multilib is off: the package carries 32-bit layers and will need it."
  say "Installing with pacman (asks for your password)"
  sudo pacman -U --noconfirm "$ARC" || die "pacman could not install the package."
else
  TMP=$(mktemp -d "${TMPDIR:-/tmp}/uplift-mako.XXXXXX")
  trap 'rm -rf "$TMP"' EXIT
  tar -xf "$ARC" -C "$TMP" || die "Could not extract $NAME."
  INST=$(find "$TMP" -maxdepth 2 -name 'Install MAKO Renderer' -type f | head -1)
  [[ -n $INST ]] || die "The archive has no 'Install MAKO Renderer' script."
  chmod +x "$INST"
  say "Running MAKO's own installer (user-local, no root)"
  bash "$INST" --install || die "MAKO's installer failed (see its output above)."
fi

PREFIX="${MAKO_INSTALL_PREFIX:-$HOME/.local}"
BIN=$(command -v mako-launch || echo "$PREFIX/bin/mako-launch")
[[ -x $BIN ]] || BIN="$PREFIX/bin/mako-launch"
[[ -x $BIN ]] || die "Installed, but mako-launch wasn't found — report it to the MAKO project."
say "MAKO Renderer $VER installed: $BIN"
cat <<TXT

Uplift drives it per game, so you don't have to copy any launch option by hand:
  uplift plan <game> --method mako --quality quality        # MAKO Scaler instead of gamescope
  uplift apply <game> --lsfg x2 --fg-backend mako           # MAKO FG instead of lsfg-vk
Its own configuration app (mako-ui) is only needed if you want to tune it by hand.
Qt 6.2+ is required for that window — on Debian/Ubuntu install the qml6-module-* packages.
TXT
