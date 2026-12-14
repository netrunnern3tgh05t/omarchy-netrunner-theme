# Installing Netrunner (step by step)

A complete install procedure, written to be followed exactly, including by
an AI agent. Each step says what to run, what you should see, and how to check
it worked. Do the steps in order. Don't skip the checks.

Repository: `https://github.com/netrunnern3tgh05t/omarchy-netrunner-theme`

## What gets installed

| Part | Where it lives | Installed by | Needs sudo |
|---|---|---|---|
| Theme: colours, wallpapers, icons, lock-field colours | `~/.config/omarchy/themes/netrunner/` (a git clone) | `install.sh`, via `omarchy-theme-install` | no |
| Branding hook: NETRUNNER in `about` / fastfetch / stock-screensaver text | `~/.config/omarchy/hooks/theme-set.d/netrunner-branding` | `install.sh` | no |
| Screensaver launcher (stand-in for `omarchy-launch-screensaver`) | `~/.local/share/omarchy-netrunner/bin/omarchy-launch-screensaver` | `install.sh` | no |
| `python-numpy` (the screensaver renderer needs it) | system package | `install.sh`, via `omarchy-pkg-add`, only if missing | asks for your password if missing |
| Hyprland PATH module (lets the launcher win) | `~/.config/hypr/netrunner.lua` plus one line in `~/.config/hypr/hyprland.lua` | `install.sh` | no |
| Boot splash, unlock prompt, login screen, shutdown picture | `/usr/local/share/netrunner-splash/`, `/etc/initcpio/install/netrunner-splash`, `/etc/mkinitcpio.conf.d/zz-netrunner-splash.conf`, `/etc/greetd/config.toml`, `netrunner-shutdown-icon.path` | `extras/apply-boot-screens.sh` | **yes** |

The branding hook and the screensaver only act while `netrunner` is the current
theme. Switching to another theme brings back Omarchy's stock screensaver and
the user's previous branding automatically. The boot splash and login screen
are system-wide and stay Netrunner until reset.

## Rules for agents

- **Never edit anything under `/usr/share/omarchy/`.** It belongs to the
  omarchy package. Everything here installs into `~/.config`, `~/.local`, or
  (with sudo) through Omarchy's own `omarchy-plymouth-set`.
- **Step 4 needs the user's sudo password.** You can't do it non-interactively.
  Ask the user to run the command in their own terminal. In Claude Code they can
  type `! <command>` so the output comes back into the conversation.
- **Keep the literal strings `org.omarchy.screensaver` and
  `org.netrunner.screensaver` out of your own shell command lines.** Omarchy's
  idle service and the Netrunner player end screensavers with `pkill -f` on
  those strings, which would match your shell and kill your command (exit code
  144). Build them from pieces when you need them: `C="org.netrunner.scr""eensaver"`.
- **Don't run `extras/apply-boot-screens.sh --preview` unattended.** It opens a
  fullscreen image viewer (`imv`) on the user's screen.
- **Starting the screensaver covers the user's whole screen.** Warn them first.
  Any key or mouse movement ends it.

## 1. Check prerequisites

```bash
omarchy version                      # Omarchy 4.x
test -f ~/.config/hypr/hyprland.lua && echo "lua hyprland config: ok"
command -v git jq hyprctl kitten     # all must resolve (kitten comes with kitty)
command -v ttfx                      # optional: plays the text scenes
```

The screensaver draws in a kitty overlay panel, so kitty must be installed (it
doesn't have to be the default terminal). Without kitty, Omarchy's stock
screensaver runs instead. If `~/.config/hypr/hyprland.lua` doesn't exist, the
system uses the old `.conf` Hyprland config. Stop here: the screensaver PATH
module needs the Lua config.

## 2. Clone the repository

```bash
git clone https://github.com/netrunnern3tgh05t/omarchy-netrunner-theme ~/Work/omarchy-netrunner-theme
cd ~/Work/omarchy-netrunner-theme
```

Any location works. The rest of this guide assumes `~/Work/omarchy-netrunner-theme`.
Keep the clone after installing: updates and uninstalling use it.

## 3. Run the installer

```bash
~/Work/omarchy-netrunner-theme/install.sh
```

In order, it:

1. installs the branding hook,
2. installs `python-numpy` if it's missing (`omarchy-pkg-add`, asks for the
   password), then the screensaver launcher and `~/.config/hypr/netrunner.lua`,
   appends this
   line to `~/.config/hypr/hyprland.lua` (saving `hyprland.lua.bak.<timestamp>`
   first):
   ```lua
   pcall(require, "hypr.netrunner") -- omarchy-netrunner-theme
   ```
   and runs `hyprctl reload`,
3. if the theme isn't installed yet, runs `omarchy-theme-install <repo url>`,
   which clones the theme into `~/.config/omarchy/themes/netrunner` and
   **switches the desktop to it**,
4. warns if fastfetch won't show the branding (see step 6).

Expected output on a fresh machine (paths use your home directory):

```
installed ~/.config/omarchy/hooks/theme-set.d/netrunner-branding
installed ~/.local/share/omarchy-netrunner/bin/omarchy-launch-screensaver and ~/.config/hypr/netrunner.lua
added Netrunner line to ~/.config/hypr/hyprland.lua (backup saved next to it)
Installing theme from https://github.com/netrunnern3tgh05t/omarchy-netrunner-theme.git
Cloning into '~/.config/omarchy/themes/netrunner'...

Done. Try it: omarchy-launch-screensaver force
Boot splash + login screen (sudo): ~/Work/omarchy-netrunner-theme/extras/apply-boot-screens.sh
```

You can safely run it again: a second run doesn't duplicate the Hyprland line or
touch the theme.

### 3a. Verify the install

Run each check; every expected result must match.

```bash
# Theme is active
cat ~/.local/state/omarchy/current/theme.name
#   -> netrunner

# Palette reached the generated configs
grep -E '^(background|foreground) ' ~/.local/state/omarchy/current/theme/kitty.conf
#   -> foreground #dfe4e6
#   -> background #1a1d20
head -1 ~/.local/state/omarchy/current/theme/hyprland.lua
#   -> local active_border_color = { colors = { "rgba(f0524aee)", "rgba(4cc26aee)" }, angle = 45 }

# Hyprland config loads the module, without errors
grep -c 'hypr.netrunner' ~/.config/hypr/hyprland.lua
#   -> 1
hyprctl configerrors
#   -> (empty)

# Programs launched by Hyprland see the launcher directory first
hyprctl dispatch "hl.dsp.exec_cmd([[sh -c 'echo \$PATH > /tmp/netrunner-path-check']])"; sleep 1
#   -> ok
cut -d: -f1 /tmp/netrunner-path-check
#   -> /home/<user>/.local/share/omarchy-netrunner/bin

# Branding was swapped (wordmark starts like this) and the user's originals backed up
head -1 ~/.config/omarchy/branding/about.txt
#   ->  ▄█████▄    ▄███████   ▄███████   ▄███████ ...
ls ~/.local/state/netrunner/branding-backup/
#   -> about.txt  screensaver.txt
```

If the PATH check shows `/usr/share/omarchy/bin` first, the module isn't
loaded. See [Troubleshooting](#troubleshooting).

### 3b. Verify the screensaver (covers the screen; warn the user)

```bash
omarchy-launch-screensaver force
```

A random block-art scene fills every monitor, above the bar. Scenes change
every 20–40 s with a glitch, and the NETRUNNER wordmark returns every few
scenes. Move the mouse or press a key to exit; the desktop and cursor must come
back. To look at one scene: `NETRUNNER_SCENE=globe omarchy-launch-screensaver force`.

To check it from a script without watching:

```bash
setsid -f omarchy-launch-screensaver force >/dev/null 2>&1 </dev/null
sleep 4
pgrep -af netrunner-player | grep -c python3
#   -> one per monitor. 0 means the STOCK screensaver ran (see Troubleshooting).
kill "$(pgrep -f 'bin/omarchy-launch-screensaver force')"
sleep 1
pgrep -f netrunner-player || echo "screensaver closed"
#   -> screensaver closed
```

Without moving the mouse, the player renders headless frames for debugging:
`~/.config/omarchy/themes/netrunner/screensaver/netrunner-player --dump /tmp/f.npz --scene worm`.

## 4. Boot splash, login and shutdown screens (optional, sudo)

On Omarchy 4.6+ the boot splash and disk-unlock prompt are a Quickshell app
inside the boot image, the login screen uses the same QML under greetd, and
the shutdown screen is Plymouth showing one picture. This step:

- adds a boot-image hook, `netrunner-splash`, that swaps in Netrunner's
  `Logo.qml` (a jack-in boot log, then the wordmark decrypts) and
  `Splash.qml` (a terminal-style `> DECRYPT KEY:` prompt), and rebuilds the
  boot image (about a minute of `mkinitcpio` output);
- points greetd's login screen at a wrapper with the same look;
- installs the `NETRUNNER // JACKING OUT` shutdown picture, plus a systemd
  path unit that puts it back whenever Omarchy rewrites it on a theme change.

Nothing under `/usr/share/omarchy` is touched. Colours still follow the active
theme. If an Omarchy update changes its splash files, the hook and the login
wrapper fall back to Omarchy's look by themselves until this theme is updated
(`extras/splash/BASE` holds the versions the overlay matches). If the splash
ever fails to start, Omarchy asks for the disk password on the console.

Preview it on the desktop first (full-screen for about 12 seconds; Escape ends
it; no sudo):

```bash
~/Work/omarchy-netrunner-theme/extras/apply-boot-screens.sh --preview
```

**The user must run the install** (sudo password):

```bash
~/Work/omarchy-netrunner-theme/extras/apply-boot-screens.sh
```

### 4a. Verify (no sudo needed)

```bash
test -f /etc/initcpio/install/netrunner-splash && echo "hook installed"
grep -o 'netrunner-splash/greeter' /etc/greetd/config.toml
#   -> netrunner-splash/greeter
systemctl is-enabled netrunner-shutdown-icon.path
#   -> enabled
cmp /var/lib/omarchy/login/shutdown.png ~/Work/omarchy-netrunner-theme/extras/splash/shutdown.png && echo "shutdown picture ok"
```

After login, Omarchy keeps a copy of the splash on screen until the desktop
has loaded (its startup cover). `install.sh` already gives that the same look,
with no sudo: a `quickshell` stand-in next to the screensaver launcher runs
Netrunner's copy of the cover for that one call and passes every other call
to `/usr/bin/quickshell`. If an Omarchy update changes the cover, Omarchy's
own shows until this theme is updated (`extras/splash/cover/BASE`).

The splash shows at the next boot, the shutdown picture at the next shutdown
or reboot. `omarchy-system-login` rewrites greetd's configuration, so run this
step again after changing login settings.

Undo everything (rebuilds the boot image):

```bash
~/Work/omarchy-netrunner-theme/extras/apply-boot-screens.sh --reset
```

## 4b. Ultrawide monitor (optional)

The wallpapers are 2560×1600. On a wider screen Omarchy scales them up to fill
the width and crops the top and bottom, which looks zoomed in. Two wide sets
are kept out of the picker; use the one that matches the screen:

| Screen | Folder | Size |
|---|---|---|
| 21:9 ultrawide | `extras/ultrawide/` (`uw-*`) | 3440×1440 |
| 32:9 super-ultrawide | `extras/superwide/` (`sw-*`) | 5120×1440 |

Swap them in on that machine. Run `git checkout backgrounds` in the theme
folder before updating it, or the pull stops on the changed files; copy the set
in again afterwards.

```bash
cd ~/.config/omarchy/themes/netrunner
# 21:9
for f in extras/ultrawide/uw-*.png; do cp "$f" "backgrounds/${f##*/uw-}"; done
# or 32:9
for f in extras/superwide/sw-*.png; do cp "$f" "backgrounds/${f##*/sw-}"; done
omarchy theme set netrunner
```

## 5. Lock screen

Nothing to install: the theme ships `shell.lock.toml`, which Omarchy merges
into the lock screen's colours when the theme is set. The password card is
near-black with green text, a red→green border (heavier along the bottom)
while typing, and red on a wrong password; the wallpaper behind it is blurred.
Omarchy only lets its own lock plugin handle the password, so the layout, the
"Enter Password" text and the missing logo can't be changed by a theme. Check it
without locking: `omarchy-shell lock preview`, then `omarchy-shell lock hidePreview`.

## 6. fastfetch (only if the installer printed a NOTE)

fastfetch shows the NETRUNNER wordmark only if its logo is the branding file,
which is Omarchy's default:

```bash
grep -n '"source"' ~/.config/fastfetch/config.jsonc
#   want: "source": "~/.config/omarchy/branding/about.txt",
```

If it points somewhere else (for example `/usr/share/omarchy/logo.txt`), ask the
user before changing their config, then:

```bash
cp ~/.config/fastfetch/config.jsonc ~/.config/fastfetch/config.jsonc.bak.$(date +%s)
sed -i 's#"source": "[^"]*"#"source": "~/.config/omarchy/branding/about.txt"#' ~/.config/fastfetch/config.jsonc
fastfetch   # logo should read NETRUNNER
```

The sed rewrites every `"source"` key; check there's only one first (the grep
above). fastfetch's text colours use the terminal's ANSI green/blue, which come
out green and steel-blue in this theme. That's expected.

## Switching themes

```bash
omarchy theme set <other-theme>   # stock screensaver + previous about/screensaver text come back
omarchy theme set netrunner       # Netrunner branding + screensaver come back
```

The boot splash and login screen don't change with the desktop theme.

## Updating

The theme and the installed helpers are two separate copies, so update both:

```bash
omarchy theme update                            # pulls ~/.config/omarchy/themes/netrunner (colours, wallpapers, screensaver)
git -C ~/Work/omarchy-netrunner-theme pull       # the clone must have no local edits
~/Work/omarchy-netrunner-theme/install.sh       # refreshes hook, launcher and Hyprland module
omarchy theme set netrunner                     # re-apply so regenerated configs pick up colour changes
```

If `extras/splash/` changed, re-run step 4.

## Uninstalling

```bash
~/Work/omarchy-netrunner-theme/install.sh --uninstall   # removes hook, launcher, Hyprland module + line; restores branding
omarchy theme set <other-theme>
omarchy theme remove netrunner
~/Work/omarchy-netrunner-theme/extras/apply-boot-screens.sh --reset   # sudo; only if step 4 was done
```

`--uninstall` puts `hyprland.lua` back exactly as it was before install.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Screensaver shows the OMARCHY logo with random effects | The stock one ran. Check `cat ~/.local/state/omarchy/current/theme.name` is `netrunner`, `test -x ~/.local/share/omarchy-netrunner/bin/omarchy-launch-screensaver`, `command -v kitten`, `/usr/bin/python3 -c 'import numpy'`, `grep hypr.netrunner ~/.config/hypr/hyprland.lua`, and the PATH check in 3a. Re-run `install.sh`. |
| Cursor stays hidden after the screensaver | The launcher was killed with SIGKILL. Run `hyprctl keyword cursor:invisible false`. |
| Screensaver doesn't close on a media key or touchscreen tap | Known gap: Omarchy only stops its own screensaver on input it didn't see. Move the mouse or press a normal key. |
| `about` / fastfetch still shows the old logo | Check the hook exists and is executable (`~/.config/omarchy/hooks/theme-set.d/netrunner-branding`), then `omarchy theme set netrunner`. For fastfetch see step 6. |
| `hyprctl configerrors` mentions netrunner | Run `install.sh --uninstall` to remove the line, then report the error. |
| Splash/login still stock after step 4 | The script didn't complete, or an Omarchy update changed its splash files (the rebuild prints `netrunner-splash: Omarchy's splash changed`). Update the theme and re-run step 4. |
| Disk password asked on a text console at boot | The splash failed to start. Run `extras/apply-boot-screens.sh --reset` and report it. |
| `omarchy-launch-screensaver force` dies right away when run by an agent | Your own command line contains a screensaver window class; see "Rules for agents". |

## Regenerating the art (maintainers)

See the README: `tools/wordmark.py` (wordmark text and SVG) and
`tools/ascii-wallpaper.py` (needs `uv`; renders the eight block-ASCII wallpapers, plus the 21:9 and 32:9 sets).
