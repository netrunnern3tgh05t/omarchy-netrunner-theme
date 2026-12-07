#!/bin/bash

# Paint the Plymouth boot splash and the SDDM login screen Netrunner:
# graphite background, orange NETRUNNER wordmark, teal password field.
#
# Omarchy before 4.6: Omarchy's own omarchy-plymouth-set, which asks for sudo,
# themes both and rebuilds the initramfs (takes a minute).
# Omarchy 4.6 and later: omarchy-plymouth-set is gone. The boot splash, login
# screen and shutdown icon take their colours from the active theme (its
# splash_* keys in colors.toml, else background/foreground/accent/red) whenever
# the theme is set; there is no command for a custom logo, so the wordmark is
# not shown. This script then (re)applies the colours with
# omarchy-theme-set-splash (no initramfs rebuild).
#
#   extras/apply-boot-screens.sh            apply
#   extras/apply-boot-screens.sh --preview  render a preview image only (before 4.6, no sudo)
#   extras/apply-boot-screens.sh --reset    restore Omarchy's stock screens

set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
bg="#1a1d20"   # colors.toml background
field="#4cb88f" # teal: field outline, lock icon, bullets (colors.toml splash_accent)
logo="$root/unlock.png"

legacy() { command -v omarchy-plymouth-set >/dev/null; }

active_is_netrunner() {
  [[ $(cat "$HOME/.local/state/omarchy/current/theme.name" 2>/dev/null) == netrunner ]]
}

case ${1:-} in
--preview)
  if legacy; then
    out=${2:-/tmp/netrunner-boot-preview.png}
    omarchy-plymouth-preview "$bg" "$field" "$logo" "$out"
  else
    echo "No preview on Omarchy 4.6+: the screens use the theme's colours (see the next boot)." >&2
    exit 1
  fi
  ;;
--reset)
  if legacy; then
    omarchy-plymouth-reset
  else
    echo "On Omarchy 4.6+ the screens follow the active theme: switch theme to change them."
  fi
  ;;
"")
  if legacy; then
    omarchy-plymouth-set "$bg" "$field" "$logo"
  elif command -v omarchy-theme-set-splash >/dev/null; then
    active_is_netrunner || { echo "Switch to the Netrunner theme first: the screens take the active theme's colours." >&2; exit 1; }
    omarchy-theme-set-splash
    echo "Boot splash, login screen and shutdown icon now use Netrunner's colours."
    echo "(Omarchy 4.6+ has no custom logo: the NETRUNNER wordmark is not shown.)"
  else
    echo "This Omarchy has neither omarchy-plymouth-set nor omarchy-theme-set-splash." >&2
    exit 1
  fi
  ;;
*)
  echo "Usage: $0 [--preview [out.png] | --reset]" >&2
  exit 1
  ;;
esac
