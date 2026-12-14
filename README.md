# Netrunner — an Omarchy theme

Block-ASCII cyberpunk on a cool graphite desktop. **Red** and **green** carry the
look, **orange** is the accent. Eight hacker-collage wallpapers drawn entirely in
block characters, a NETRUNNER wordmark in the Omarchy logo's pixel letterforms,
and an animated block-art screensaver: fifteen scenes of break-ins, worms,
intercepts and hijacked drones.

![preview](preview.png)

## Install

**Full step-by-step guide with checks, updating, uninstalling and
troubleshooting: [INSTALL.md](INSTALL.md).** Quick version:

```bash
git clone https://github.com/netrunnern3tgh05t/omarchy-netrunner-theme ~/Work/omarchy-netrunner-theme
~/Work/omarchy-netrunner-theme/install.sh                        # theme + screensaver + branding
~/Work/omarchy-netrunner-theme/extras/apply-boot-screens.sh      # optional: boot splash, login, shutdown (sudo)
```

`install.sh` installs the theme (via `omarchy theme install`) and switches to it,
then adds the screensaver and the NETRUNNER branding for `about`, fastfetch
and the screensaver text. Those follow the theme: switch to another theme and you
get Omarchy's stock screensaver and your previous branding back. The boot splash
(jack-in log, decrypting wordmark, `> DECRYPT KEY:` prompt), login screen and
`// JACKING OUT` shutdown picture are system-wide; `apply-boot-screens.sh --preview`
plays the splash on the desktop and `--reset` restores Omarchy's.

Theme only (colours, wallpapers, icons, lock-field colours, no extras):

```bash
omarchy theme install https://github.com/netrunnern3tgh05t/omarchy-netrunner-theme
```

## What's inside

| Path | What |
|---|---|
| `colors.toml` | Palette; Omarchy generates terminal, bar, btop, nvim, VS Code, Chromium and Hyprland configs from it |
| `backgrounds/` | 8 block-ASCII wallpapers at 2560×1600 (`1-netrunner` is the default) |
| `extras/ultrawide/` | The same 8 at 3440×1440 (21:9), kept out of the picker; see INSTALL.md to use them |
| `extras/superwide/` | The same 8 at 5120×1440 (32:9 super-ultrawide), also out of the picker |
| `shell.lock.toml` | Lock screen colours: terminal-green text on a near-black card, red→green border |
| `unlock.png` | Orange wordmark for the boot splash and login screen (Omarchy's lock screen has no logo) |
| `branding/netrunner.txt` | Wordmark as half-block text (`about`, fastfetch) |
| `branding/scenes/` | Text scenes the screensaver mixes in (played with `ttfx`): jack-in, ICE breach, daemon upload, manifesto, greetz, trace |
| `screensaver/` | The block-art player (`netrunner-player`), the `omarchy-launch-screensaver` stand-in and the Hyprland PATH module |
| `hooks/theme-set.d/` | Swaps branding on theme change |
| `extras/` | Boot splash / login / shutdown overlay for Omarchy 4.6+ (`apply-boot-screens.sh`, `splash/`) |
| `INSTALL.md` | Full install guide |
| `screensaver/quickshell` | Shows Netrunner's login startup cover (wordmark + JACKING IN bar) in place of Omarchy's; every other call passes through |
| `tools/` | Generators for the wordmark, the wallpapers and the shutdown picture |

### Palette

| Role | Hex |
|---|---|
| background | `#1a1d20` |
| foreground | `#dfe4e6` |
| red | `#f0524a` |
| green | `#4cc26a` |
| accent / orange | `#ff8c1a` |

### Regenerating art

```bash
tools/wordmark.py txt > branding/netrunner.txt
tools/wordmark.py svg --cell 8 --fill '#ff8c1a' | magick -background none - -gravity center -extent 800x188 PNG32:unlock.png
tools/ascii-wallpaper.py all --out backgrounds                    # needs uv; 2560x1600
tools/ascii-wallpaper.py all --size 3440x1440   # 21:9, into extras/ultrawide/
tools/ascii-wallpaper.py all --size 5120x1440   # 32:9, into extras/superwide/
```

### The screensaver

`screensaver/netrunner-player` is a Python + numpy renderer that draws
everything with block characters (half and quarter blocks, box drawing,
katakana/hex data glyphs) in true colour, with a soft bloom. It shuffles
fifteen scenes, 20–40 s each, joined by glitch transitions, and brings the
wordmark back every 3–4 scenes:

rain · skyline · intrusion terminal · globe · stolen cyberware blueprints · chip ·
servers · street camera · blackout · worm · cipher · intercept · drones · heap ·
wordmark

If `ttfx` is installed, the six text scenes in `branding/scenes/` are mixed in
too. Each scene can be played alone for testing:
`NETRUNNER_SCENE=worm omarchy-launch-screensaver force`.

Omarchy's idle service and the menu run `omarchy-launch-screensaver`, and
Omarchy puts its own bin first on the PATH of everything Hyprland launches, so
the installer:

- puts a stand-in `omarchy-launch-screensaver` in
  `~/.local/share/omarchy-netrunner/bin` (the only file in that directory),
- installs `~/.config/hypr/netrunner.lua`, which moves that directory ahead of
  Omarchy's bin on Hyprland's PATH,
- adds one marked line to `~/.config/hypr/hyprland.lua` to load it (a backup is
  saved next to it).

While the current theme is `netrunner` the stand-in opens a full-screen kitty
overlay panel (`kitten panel`) on every monitor and runs the player there. The
panel sits above the bar, so nothing needs hiding. Any key or mouse movement
ends it on all monitors. With another theme, or without kitty or
`python-numpy`, it hands over to Omarchy's stock screensaver untouched.
`install.sh` installs `python-numpy` if it's missing. kitty doesn't have to be
your default terminal, only installed. `./install.sh --uninstall` removes all
three pieces.

### fastfetch

fastfetch shows the NETRUNNER wordmark only if its logo points at
`~/.config/omarchy/branding/about.txt`, which is Omarchy's default. The installer
warns you if your `~/.config/fastfetch/config.jsonc` uses a different logo.
