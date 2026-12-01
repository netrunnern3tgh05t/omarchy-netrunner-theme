# Installing Netrunner (step by step)

A complete install procedure, written to be followed exactly, including by
an AI agent. Each step says what to run, what you should see, and how to check
it worked. Do the steps in order. Don't skip the checks.

Repository: `https://github.com/netrunnern3tgh05t/omarchy-netrunner-theme`

## What gets installed

| Part | Where it lives | Installed by | Needs sudo |
|---|---|---|---|
| Theme: colours, wallpapers, icons, lock-field colours | `~/.config/omarchy/themes/netrunner/` (a git clone) | `install.sh`, via `omarchy-theme-install` | no |
| Branding hook: NETRUNNER in `about` / fastfetch / screensaver text | `~/.config/omarchy/hooks/theme-set.d/netrunner-branding` | `install.sh` | no |
| Screensaver shim | `~/.local/share/omarchy-netrunner/bin/omarchy-screensaver` | `install.sh` | no |
| Hyprland PATH module (lets the shim win) | `~/.config/hypr/netrunner.lua` plus one line in `~/.config/hypr/hyprland.lua` | `install.sh` | no |
| Boot splash (Plymouth) + login screen (SDDM) | `/usr/share/plymouth/themes/omarchy/`, `/usr/share/sddm/themes/omarchy/` | `extras/apply-boot-screens.sh` | **yes** |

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
- **Keep the literal string `org.omarchy.screensaver` out of your own shell
  command lines.** Omarchy's launcher checks for a running screensaver with
  `pgrep -f` on that string, and its exit path runs `pkill -f` on it. Either
  will match your shell and break the test or kill your command (exit code 144).
  Build it from pieces when you need it: `C="org.omarchy.scr""eensaver"`.
- **Don't run `extras/apply-boot-screens.sh --preview` unattended.** It opens a
  fullscreen image viewer (`imv`) on the user's screen.
- **Starting the screensaver covers the user's whole screen.** Warn them first.
  Any key ends it.

## 1. Check prerequisites

```bash
omarchy version                      # Omarchy 4.x
test -f ~/.config/hypr/hyprland.lua && echo "lua hyprland config: ok"
command -v git ttfx jq socat hyprctl # all must resolve (ttfx/jq/socat ship with Omarchy)
xdg-terminal-exec --print-id         # must be one of: kitty, Alacritty, ghostty, foot
```

The screensaver only works in kitty, Alacritty, ghostty or foot; that's an Omarchy
limitation. If `~/.config/hypr/hyprland.lua` doesn't exist, the system uses the
old `.conf` Hyprland config. Stop here: the screensaver PATH module needs the
Lua config.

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
2. installs the screensaver shim and `~/.config/hypr/netrunner.lua`, appends this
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
installed ~/.local/share/omarchy-netrunner/bin/omarchy-screensaver and ~/.config/hypr/netrunner.lua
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
#   -> local active_border_color = { colors = { "rgba(ff8c1aee)", "rgba(4cb88fee)" }, angle = 45 }

# Hyprland config loads the module, without errors
grep -c 'hypr.netrunner' ~/.config/hypr/hyprland.lua
#   -> 1
hyprctl configerrors
#   -> (empty)

# Programs launched by Hyprland see the shim directory first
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

You should see the NETRUNNER logo drawn by a random effect on a graphite
background, then a hacking scene (BBS jack-in, ICE breach, daemon upload,
manifesto, greetz or trace), then the logo again, and so on. **The top bar must
not be visible** while it runs. Press any key to exit; the bar must come back.

To check it from a script without watching:

```bash
C="org.omarchy.scr""eensaver"
setsid -f omarchy-launch-screensaver force >/dev/null 2>&1 </dev/null
sleep 6
pgrep -a ttfx | grep -o 'themes/netrunner/branding/[^ ]*'
#   -> themes/netrunner/branding/netrunner.txt   (or .../scenes/0N-*.txt)
#      Seeing ~/.config/omarchy/branding/screensaver.txt instead means the STOCK screensaver ran.
omarchy-toggle-enabled bar-off && echo "bar hidden"
#   -> bar hidden
kill "$(hyprctl clients -j | jq -r --arg c "$C" '.[] | select(.class==$c) | .pid')"
sleep 2
omarchy-toggle-enabled bar-off || echo "bar restored"
#   -> bar restored
hyprctl keyword cursor:invisible false >/dev/null
```

## 4. Boot splash and login screen (optional, sudo)

This repaints the Plymouth boot splash (including the disk-encryption password
prompt) and the SDDM login screen: graphite background, orange NETRUNNER logo,
teal password field. It uses Omarchy's own `omarchy-plymouth-set`, which
rebuilds the initramfs/UKI. That takes about a minute and prints a lot of
`mkinitcpio` output; the `Possibly missing firmware` warnings are normal.

**The user must run this** (sudo password):

```bash
~/Work/omarchy-netrunner-theme/extras/apply-boot-screens.sh
```

It should end with lines like `Initcpio image generation successful` and
`Updated: /boot/limine.conf`.

### 4a. Verify (no sudo needed)

```bash
cmp /usr/share/plymouth/themes/omarchy/logo.png ~/Work/omarchy-netrunner-theme/unlock.png && echo "splash logo ok"
cmp /usr/share/sddm/themes/omarchy/logo.png     ~/Work/omarchy-netrunner-theme/unlock.png && echo "login logo ok"
grep SetBackgroundTopColor /usr/share/plymouth/themes/omarchy/omarchy.script
#   -> Window.SetBackgroundTopColor(0.102, 0.114, 0.125);   (stock Omarchy is 0.101, 0.105, 0.149)
grep -o '#1a1d20' /usr/share/sddm/themes/omarchy/Main.qml
#   -> #1a1d20
```

If `cmp` reports a difference, the script didn't complete. Ask the user for its
output. The user sees the result on the next logout (login screen) and the next
reboot (splash).

## 5. Lock screen

Nothing to install. Omarchy's lock (`omarchy system lock`) is the blurred
wallpaper plus a password field. Its colours come from the theme: graphite
field, orange→teal gradient border, red on a wrong password. Omarchy's lock has
no logo slot, so the NETRUNNER logo doesn't appear there. That's by design.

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
out teal and steel-blue in this theme. That's expected.

## Switching themes

```bash
omarchy theme set <other-theme>   # stock screensaver + previous about/screensaver text come back
omarchy theme set netrunner       # Netrunner branding + screensaver loop come back
```

The boot splash and login screen don't change with the desktop theme.

## Updating

The theme and the installed helpers are two separate copies, so update both:

```bash
omarchy theme update                            # pulls ~/.config/omarchy/themes/netrunner (colours, wallpapers, scenes, loop)
git -C ~/Work/omarchy-netrunner-theme pull       # the clone must have no local edits
~/Work/omarchy-netrunner-theme/install.sh       # refreshes hook, shim and Hyprland module
omarchy theme set netrunner                     # re-apply so regenerated configs pick up colour changes
```

If `unlock.png` changed, re-run step 4.

## Uninstalling

```bash
~/Work/omarchy-netrunner-theme/install.sh --uninstall   # removes hook, shim, Hyprland module + line; restores branding
omarchy theme set <other-theme>
omarchy theme remove netrunner
~/Work/omarchy-netrunner-theme/extras/apply-boot-screens.sh --reset   # sudo; only if step 4 was done
```

`--uninstall` puts `hyprland.lua` back exactly as it was before install.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Screensaver shows the OMARCHY logo with random effects | The stock one ran. Check `cat ~/.local/state/omarchy/current/theme.name` is `netrunner`, `test -x ~/.local/share/omarchy-netrunner/bin/omarchy-screensaver`, `grep hypr.netrunner ~/.config/hypr/hyprland.lua`, and the PATH check in 3a. Re-run `install.sh`. |
| Top bar visible over the screensaver | You're on another theme (Omarchy's stock screensaver has this upstream bug) or an old copy of the loop. Run `omarchy theme update`. |
| Top bar stays hidden after the screensaver | The screensaver was killed with SIGKILL. Run `omarchy toggle bar off`. |
| `about` / fastfetch still shows the old logo | Check the hook exists and is executable (`~/.config/omarchy/hooks/theme-set.d/netrunner-branding`), then `omarchy theme set netrunner`. For fastfetch see step 6. |
| `hyprctl configerrors` mentions netrunner | Run `install.sh --uninstall` to remove the line, then report the error. |
| Splash/login still stock after step 4 | The script didn't complete (wrong password, or cancelled). Re-run it and check 4a. |
| `omarchy-launch-screensaver force` does nothing when run by an agent | Your own command line contains `org.omarchy.screensaver`; see "Rules for agents". |

## Regenerating the art (maintainers)

See the README: `tools/wordmark.py` (wordmark text and SVG) and
`tools/make-wallpaper.py` (needs `uv`; renders the two NETRUNNER wallpapers).
