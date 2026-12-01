# Netrunner — an Omarchy theme

Brutalist concrete, blood-red light, teal shadows. A cool graphite desktop with
an **orange** primary accent and **teal** secondary, a NETRUNNER wordmark drawn
in the Omarchy logo's pixel letterforms, boot splash and login screens to match, and
a cyberpunk hacking screensaver loop.

![preview](preview.png)

## Install

```bash
omarchy theme install https://github.com/netrunnern3tgh05t/omarchy-netrunner-theme
```

That gives you colours, wallpapers and icons, and themes the lock screen's password field. For the
screensaver loop and the NETRUNNER branding in `about`, also run the installer
from a clone:

```bash
git clone https://github.com/netrunnern3tgh05t/omarchy-netrunner-theme ~/Work/omarchy-netrunner-theme
~/Work/omarchy-netrunner-theme/install.sh          # --uninstall to remove
```

Both extras follow the theme: switch to another theme and you get Omarchy's
stock screensaver and your previous branding back.

### Boot splash + login screen (optional, needs sudo)

```bash
extras/apply-boot-screens.sh --preview   # render a preview image, no changes
extras/apply-boot-screens.sh             # apply to Plymouth + SDDM (sudo)
extras/apply-boot-screens.sh --reset     # back to Omarchy's stock screens
```

These are system-wide and stay Netrunner regardless of the desktop theme.

## What's inside

| Path | What |
|---|---|
| `colors.toml` | Palette; Omarchy generates terminal, bar, btop, nvim, VS Code, Chromium and Hyprland configs from it |
| `backgrounds/` | 5 scenes + 2 NETRUNNER wallpapers (`1-corridor` is the default) |
| `unlock.png` | Orange wordmark for the boot splash and login screen (Omarchy's lock screen has no logo) |
| `branding/netrunner.txt` | Wordmark as half-block text (screensaver, `about`) |
| `branding/scenes/` | Screensaver scenes: jack-in, ICE breach, daemon upload, manifesto, greetz, trace |
| `screensaver/` | Scene loop (`netrunner-screensaver`), the `omarchy-screensaver` shim and the Hyprland PATH module |
| `hooks/theme-set.d/` | Swaps branding on theme change |
| `extras/` | Plymouth/SDDM script |
| `tools/` | Generators for the wordmark and the NETRUNNER wallpapers |

### Palette

| Role | Hex |
|---|---|
| background | `#1a1d20` |
| foreground | `#dfe4e6` |
| accent / orange | `#ff8c1a` |
| teal (green) | `#4cb88f` |
| red (errors) | `#f0524a` |

### Regenerating art

```bash
tools/wordmark.py txt > branding/netrunner.txt
tools/wordmark.py svg --cell 8 --fill '#ff8c1a' | magick -background none - -gravity center -extent 800x188 PNG32:unlock.png
tools/make-wallpaper.py glow backgrounds/2-netrunner-glow.jpg   # needs uv
tools/make-wallpaper.py red  backgrounds/3-netrunner-red.jpg
```

### How the screensaver hooks in

Omarchy's idle service runs `omarchy-launch-screensaver`, which opens a
fullscreen terminal running `omarchy-screensaver`. Omarchy puts its own bin
first on the PATH of everything Hyprland launches, so the installer:

- puts a shim named `omarchy-screensaver` in `~/.local/share/omarchy-netrunner/bin`
  (the only file in that directory),
- installs `~/.config/hypr/netrunner.lua`, which moves that directory ahead of
  Omarchy's bin on Hyprland's PATH,
- adds one marked line to `~/.config/hypr/hyprland.lua` to load it (a backup is
  saved next to it).

The shim runs the Netrunner loop when the current theme is `netrunner` and
otherwise execs the stock `/usr/bin/omarchy-screensaver`. While it runs it hides
the shell bar (`omarchy toggle bar`), which otherwise stays on top of fullscreen
windows in special workspaces, and brings the bar back on exit (key, focus
loss, lock, or the window being closed). Test it with
`omarchy-launch-screensaver force`. `./install.sh --uninstall` removes all three.

### fastfetch

fastfetch shows the NETRUNNER wordmark only if its logo points at
`~/.config/omarchy/branding/about.txt`, which is Omarchy's default. The installer
warns you if your `~/.config/fastfetch/config.jsonc` uses a different logo.
