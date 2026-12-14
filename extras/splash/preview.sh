#!/bin/bash

# Preview the Netrunner boot splash on the desktop, without rebooting: Omarchy's
# splash QML with Netrunner's Logo.qml and Splash.qml on top, driven by a
# stand-in shell that plays a boot (preview/shell.qml). Full-screen for about
# 12 seconds; Escape ends it early. Colours come from the current theme.
#
#   extras/splash/preview.sh

set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
upstream=/usr/share/omarchy/default/splash/ui
dir=$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/netrunner-splash.XXXXXX")
trap 'rm -rf "$dir"' EXIT

cp "$upstream"/*.qml "$dir"/
rm -f "$dir/shell.qml" "$dir/greeter.qml"
cp "$here"/ui/*.qml "$dir"/
cp "$here/preview/shell.qml" "$dir/shell.qml"

colors=/var/lib/omarchy/login/colors
if [[ -r $colors ]]; then
  while IFS='=' read -r key value; do
    case $key in
      background) export NR_BG=$value ;;
      foreground) export NR_FG=$value ;;
      accent) export NR_ACCENT=$value ;;
      error) export NR_ERROR=$value ;;
    esac
  done <"$colors"
fi

quickshell --path "$dir"
