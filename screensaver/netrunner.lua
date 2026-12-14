-- omarchy-netrunner-theme: put the Netrunner screensaver launcher ahead of Omarchy's
-- bin on the PATH of everything Hyprland launches (Omarchy's envs.lua puts its
-- own bin first, which would otherwise always win). The directory holds only
-- omarchy-launch-screensaver, which runs Omarchy's stock screensaver unless
-- Netrunner is the current theme. Installed and removed by install.sh.

local shim_dir = os.getenv("HOME") .. "/.local/share/omarchy-netrunner/bin"
local omarchy_bin = (os.getenv("OMARCHY_PATH") or "/usr/share/omarchy") .. "/bin"
local path = { shim_dir, omarchy_bin }
for entry in (os.getenv("PATH") or "/usr/local/bin:/usr/bin"):gmatch("[^:]+") do
  if entry ~= shim_dir and entry ~= omarchy_bin then table.insert(path, entry) end
end
hl.env("PATH", table.concat(path, ":"))
