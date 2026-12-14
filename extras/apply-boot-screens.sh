#!/bin/bash

# Netrunner boot screens (system-wide, needs sudo).
#
# Omarchy 4.6 and later draw the boot splash and the disk-unlock prompt with
# Quickshell inside the boot image (the omarchy-splash hook), the login screen
# with the same QML under greetd, and the shutdown screen with Plymouth. This
# installs, without touching Omarchy's own files:
#
#   - a boot-image hook (netrunner-splash) that swaps in Netrunner's Logo.qml
#     (jack-in boot log, then the wordmark decrypts) and Splash.qml (terminal
#     style "> DECRYPT KEY:" prompt), then rebuilds the boot image;
#   - a greeter wrapper that gives the greetd login screen the same look;
#   - the NETRUNNER // JACKING OUT shutdown picture, kept in place by a
#     systemd path unit when Omarchy rewrites it on a theme change.
#
# Colours still come from the active theme (its splash_* keys). If an Omarchy
# update changes the splash files, the hook and the greeter fall back to
# Omarchy's look by themselves until the theme is updated. If the splash ever
# fails to start, Omarchy asks for the disk password on the console instead.
#
#   extras/apply-boot-screens.sh            install / update
#   extras/apply-boot-screens.sh --preview  play the boot splash on the desktop (no sudo)
#   extras/apply-boot-screens.sh --reset    remove all of it and rebuild the boot image
#
# Omarchy before 4.6 used Plymouth for all of these: there this only recolours
# them through omarchy-plymouth-set.

set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
src=$root/extras/splash
nr=/usr/local/share/netrunner-splash
hook=/etc/initcpio/install/netrunner-splash
conf=/etc/mkinitcpio.conf.d/zz-netrunner-splash.conf
greetd=/etc/greetd/config.toml
stock_greeter=/usr/share/omarchy/default/splash/greeter
units=(netrunner-shutdown-icon.service netrunner-shutdown-icon.path)
icon=/var/lib/omarchy/login/shutdown.png

legacy() { command -v omarchy-plymouth-set >/dev/null; }

rebuild() {
  echo "Rebuilding the boot image (about a minute)..."
  sudo /usr/bin/omarchy-update-boot-splash
}

install_all() {
  if [[ ! -d /usr/share/omarchy/default/splash/ui ]]; then
    echo "This Omarchy has no Quickshell boot splash (default/splash/ui); nothing to do." >&2
    exit 1
  fi
  if ! grep -v '^#' "$src/BASE" | (cd /usr/share/omarchy/default/splash/ui && sha256sum --quiet --check --status); then
    echo "Omarchy's splash files differ from the ones Netrunner's overlay was made for." >&2
    echo "Update the theme (git pull) and try again; nothing was changed." >&2
    exit 1
  fi

  sudo install -Dm644 "$src/BASE" "$nr/BASE"
  sudo install -Dm644 "$src/ui/Logo.qml" "$nr/ui/Logo.qml"
  sudo install -Dm644 "$src/ui/Splash.qml" "$nr/ui/Splash.qml"
  sudo install -Dm644 "$src/shutdown.png" "$nr/shutdown.png"
  sudo install -Dm755 "$src/system/greeter" "$nr/greeter"
  sudo install -Dm644 "$src/system/initcpio-install" "$hook"
  sudo install -Dm644 "$src/system/mkinitcpio.conf" "$conf"
  for unit in "${units[@]}"; do
    sudo install -Dm644 "$src/system/$unit" "/etc/systemd/system/$unit"
  done
  echo "installed $nr, $hook, $conf"

  # The login screen: point greetd's greeter at the wrapper.
  if [[ -f $greetd ]] && sudo grep -qE "$stock_greeter[ \"]" "$greetd"; then
    sudo cp "$greetd" "$greetd.bak.netrunner"
    sudo sed -i -E "s#$stock_greeter([ \"])#$nr/greeter\\1#" "$greetd"
    echo "login screen: greetd now runs $nr/greeter (backup: $greetd.bak.netrunner)"
  elif [[ -f $greetd ]] && sudo grep -qF "$nr/greeter" "$greetd"; then
    echo "login screen: already Netrunner's"
  else
    echo "NOTE: $greetd doesn't run Omarchy's greeter; login screen left alone." >&2
  fi

  # The shutdown picture, now and whenever Omarchy rewrites it.
  sudo systemctl daemon-reload
  sudo systemctl enable --now netrunner-shutdown-icon.path >/dev/null
  sudo systemctl start netrunner-shutdown-icon.service
  echo "shutdown picture: $icon"

  rebuild
  echo
  echo "Done. You'll see the splash at the next boot, the shutdown picture at the next"
  echo "shutdown or reboot. Undo with: $0 --reset"
}

reset_all() {
  if [[ -f $greetd ]] && sudo grep -qF "$nr/greeter" "$greetd"; then
    sudo sed -i -E "s#$nr/greeter([ \"])#$stock_greeter\\1#" "$greetd"
    echo "login screen: back to Omarchy's greeter"
  fi
  sudo systemctl disable --now netrunner-shutdown-icon.path >/dev/null 2>&1 || true
  for unit in "${units[@]}"; do
    sudo rm -f "/etc/systemd/system/$unit"
  done
  sudo systemctl daemon-reload
  sudo rm -f "$hook" "$conf"
  sudo rm -rf "$nr"
  # Omarchy's own shutdown icon for the current theme.
  sudo rm -f "$icon"
  command -v omarchy-theme-set-splash >/dev/null && omarchy-theme-set-splash || true
  echo "removed $hook, $conf, $nr and the shutdown picture"
  rebuild
  echo "Done: Omarchy's boot splash, login screen and shutdown screen are back."
}

case ${1:-} in
--preview)
  exec "$src/preview.sh"
  ;;
--reset)
  if legacy; then
    omarchy-plymouth-reset
  else
    reset_all
  fi
  ;;
"")
  if legacy; then
    omarchy-plymouth-set "#1a1d20" "#4cc26a" "$root/unlock.png"
  else
    install_all
  fi
  ;;
*)
  echo "Usage: $0 [--preview | --reset]" >&2
  exit 1
  ;;
esac
