#!/bin/bash

# omarchy-netrunner-theme installer.
#
# The theme itself installs the normal way:
#   omarchy theme install https://github.com/netrunnern3tgh05t/omarchy-netrunner-theme
# This script adds the parts that live outside a theme directory:
#   - the screensaver: an omarchy-launch-screensaver stand-in in its own
#     directory, put ahead of Omarchy's bin on Hyprland's PATH by a small
#     Hyprland module (~/.config/hypr/netrunner.lua); it plays the block-art
#     scene loop in kitty overlay panels (needs python-numpy)
#   - the login startup cover: a quickshell stand-in in the same directory
#     that, for the one call omarchy-launch-shell makes to show its startup
#     cover, runs Netrunner's copy (wordmark + JACKING IN bar, continuing the
#     boot splash); every other call goes straight to /usr/bin/quickshell
#   - the theme-set hook that swaps the about/screensaver branding to NETRUNNER
# All of them only act while Netrunner is the current theme.
#
#   ./install.sh               install (and install the theme first if missing)
#   ./install.sh --uninstall   remove everything above, restore branding
#
# Boot splash + login screen need sudo and are separate: extras/apply-boot-screens.sh

set -euo pipefail

repo=$(cd "$(dirname "$0")" && pwd)
theme_dir="$HOME/.config/omarchy/themes/netrunner"
bin_dir="$HOME/.local/share/omarchy-netrunner/bin"
launcher="$bin_dir/omarchy-launch-screensaver"
old_shim="$bin_dir/omarchy-screensaver" # v1 (Omarchy < 4.6) hooked the screensaver here
qs_shim="$bin_dir/quickshell"
splash_dir="$HOME/.local/share/omarchy-netrunner/splash"
hypr_module="$HOME/.config/hypr/netrunner.lua"
hypr_config="$HOME/.config/hypr/hyprland.lua"
hypr_line='pcall(require, "hypr.netrunner") -- omarchy-netrunner-theme'
hook="$HOME/.config/omarchy/hooks/theme-set.d/netrunner-branding"
current_theme() { cat "$HOME/.local/state/omarchy/current/theme.name" 2>/dev/null || true; }

reload_hyprland() {
  pgrep -x Hyprland >/dev/null || return 0
  hyprctl reload >/dev/null
  local errors
  errors=$(hyprctl configerrors 2>/dev/null | grep -v '^$' || true)
  if [[ -n $errors && $errors != *"no errors"* ]]; then
    echo "Hyprland reports config errors:" >&2
    echo "$errors" >&2
    return 1
  fi
}

do_uninstall() {
  if [[ -f $hypr_config ]] && grep -qF "$hypr_line" "$hypr_config"; then
    # Drop the line plus the blank line the installer put before it.
    grep -vF "$hypr_line" "$hypr_config" | sed -e :a -e '/^\n*$/{$d;N;ba' -e '}' >"$hypr_config.tmp" &&
      mv "$hypr_config.tmp" "$hypr_config"
    echo "removed Netrunner line from $hypr_config"
  fi
  rm -f "$hypr_module" "$launcher" "$old_shim" "$qs_shim"
  rm -rf "$splash_dir"
  rmdir -p "$bin_dir" 2>/dev/null || true
  echo "removed $hypr_module, $launcher, $qs_shim and $splash_dir"
  reload_hyprland

  if [[ -f $hook ]]; then
    bash "$hook" __restore__ # any name other than netrunner restores the backed-up branding
    rm -f "$hook"
    echo "removed $hook (branding restored)"
  fi
  echo "Theme files remain; remove them with: omarchy theme remove netrunner"
}

do_install() {
  command -v omarchy >/dev/null || { echo "Omarchy not found." >&2; exit 1; }

  # Hook first, so the theme switch below already swaps the branding.
  install -Dm755 "$repo/hooks/theme-set.d/netrunner-branding" "$hook"
  echo "installed $hook"

  if ! /usr/bin/python3 -c 'import numpy' 2>/dev/null; then
    echo "The screensaver needs python-numpy; installing it."
    omarchy-pkg-add python-numpy || echo "WARNING: python-numpy missing; Omarchy's stock screensaver will run instead." >&2
  fi

  rm -f "$old_shim"
  install -Dm755 "$repo/screensaver/omarchy-launch-screensaver" "$launcher"
  install -Dm644 "$repo/screensaver/netrunner.lua" "$hypr_module"
  install -Dm755 "$repo/screensaver/quickshell" "$qs_shim"
  install -Dm644 "$repo/extras/splash/ui/Logo.qml" "$splash_dir/Logo.qml"
  install -Dm644 "$repo/extras/splash/cover/startup-cover.qml" "$splash_dir/startup-cover.qml"
  install -Dm644 "$repo/extras/splash/cover/BASE" "$splash_dir/BASE"
  echo "installed $launcher, $qs_shim, $splash_dir and $hypr_module"
  if [[ -f $hypr_config ]] && ! grep -qF "$hypr_line" "$hypr_config"; then
    cp "$hypr_config" "$hypr_config.bak.$(date +%s)"
    printf '\n%s\n' "$hypr_line" >>"$hypr_config"
    echo "added Netrunner line to $hypr_config (backup saved next to it)"
  fi
  reload_hyprland

  if [[ ! -d $theme_dir ]]; then
    src=$(git -C "$repo" remote get-url origin 2>/dev/null || echo "$repo")
    echo "Installing theme from $src"
    omarchy-theme-install "$src" # also switches to it
  elif [[ $(current_theme) == netrunner ]]; then
    bash "$hook" netrunner
  fi

  # fastfetch only shows the branding if its logo points at about.txt (Omarchy's default).
  ff="$HOME/.config/fastfetch/config.jsonc"
  if [[ -f $ff ]] && ! grep -q 'omarchy/branding/about.txt' "$ff"; then
    echo "NOTE: $ff does not use ~/.config/omarchy/branding/about.txt as its logo," >&2
    echo "      so fastfetch won't show the NETRUNNER wordmark." >&2
  fi

  echo
  echo "Done. Try it: omarchy-launch-screensaver force"
  echo "Boot splash + login screen (sudo): $repo/extras/apply-boot-screens.sh"
}

case ${1:-} in
--uninstall) do_uninstall ;;
"") do_install ;;
*) echo "Usage: $0 [--uninstall]" >&2; exit 1 ;;
esac
