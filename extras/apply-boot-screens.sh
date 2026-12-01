#!/bin/bash

# Paint the Plymouth boot splash and the SDDM login screen Netrunner:
# graphite background, orange NETRUNNER wordmark, teal password field.
# Uses Omarchy's own omarchy-plymouth-set, which asks for sudo and themes both.
#
#   extras/apply-boot-screens.sh            apply (rebuilds the initramfs, takes a minute)
#   extras/apply-boot-screens.sh --preview  render a preview image only (no sudo)
#   extras/apply-boot-screens.sh --reset    restore Omarchy's stock screens

set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
bg="#1a1d20"   # colors.toml background
field="#4cb88f" # teal: field outline, lock icon, bullets
logo="$root/unlock.png"

case ${1:-} in
--preview)
  out=${2:-/tmp/netrunner-boot-preview.png}
  omarchy-plymouth-preview "$bg" "$field" "$logo" "$out"
  ;;
--reset)
  omarchy-plymouth-reset
  ;;
"")
  omarchy-plymouth-set "$bg" "$field" "$logo"
  ;;
*)
  echo "Usage: $0 [--preview [out.png] | --reset]" >&2
  exit 1
  ;;
esac
