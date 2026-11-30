-- Optional machine-profile reader. Missing profile preserves legacy T02 behavior.
local M = {}
function M.read()
  local root = vim.env.XDG_CONFIG_HOME
  if not root or root == "" then root = vim.env.HOME .. "/.config" end
  local path = root .. "/nvim-bootstrap/machine-profile.json"
  local info = vim.uv.fs_lstat(path)
  if not info then return nil end
  if info.type ~= "file" then error("Unsafe machine profile") end
  local ok, value = pcall(vim.json.decode, table.concat(vim.fn.readfile(path), "\n"))
  if not ok or type(value) ~= "table" or
      (value.id ~= "asus-mint-xfce" and value.id ~= "desktop-legacy") or
      type(value.visual) ~= "table" or type(value.visual.t02_enabled) ~= "boolean" then
    error("Invalid machine profile")
  end
  if value.id == "asus-mint-xfce" and value.visual.t02_enabled ~= false then
    error("ASUS profile must disable T02")
  end
  return value
end
function M.t02_enabled()
  local profile = M.read()
  return profile == nil or profile.visual.t02_enabled
end
return M
