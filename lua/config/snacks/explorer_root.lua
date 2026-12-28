local M = {}

local javascript = { { "package.json", "deno.json", "deno.jsonc" }, { "tsconfig.json", "jsconfig.json" } }
local web = { "package.json", { "index.html", "index.htm" } }
local sql = { ".sqllens.json" }
local markers = {
  javascript = javascript,
  javascriptreact = javascript,
  typescript = javascript,
  typescriptreact = javascript,
  dart = { "pubspec.yaml" },
  elixir = { "mix.exs" },
  eelixir = { "mix.exs" },
  heex = { "mix.exs" },
  zig = { { "build.zig", "build.zig.zon" } },
  sql = sql,
  mysql = sql,
  html = web,
  css = web,
  scss = web,
  less = web,
}

function M.resolve(buf)
  local fallback = LazyVim.root({ buf = buf })
  local file = vim.api.nvim_buf_get_name(buf)
  if file == "" or vim.bo[buf].buftype ~= "" then
    return fallback
  end

  local workspace = require("config.workspace").root()
  local relative = vim.fs.relpath(workspace, file)
  local project = relative and relative:match("^([^/]+/[^/]+)/")
  project = project and vim.fs.joinpath(workspace, project)

  local patterns = markers[vim.bo[buf].filetype]
  local home = vim.fs.normalize(vim.uv.os_homedir())
  local detected = patterns and vim.fs.root(file, patterns)
  if detected and detected ~= home and detected ~= "/" and (not project or vim.fs.relpath(project, detected)) then
    return detected
  end

  if project then
    if not patterns and vim.fs.relpath(project, fallback) and vim.fs.relpath(fallback, file) then
      return fallback
    end
    return project
  elseif not patterns then
    return fallback
  end

  for _, match in ipairs(LazyVim.root.detect({ buf = buf, spec = { "lsp", ".git" } })) do
    for _, root in ipairs(match.paths) do
      if root ~= home and root ~= "/" and vim.fs.relpath(root, file) then
        return root
      end
    end
  end
  return vim.fs.dirname(file)
end

function M.toggle()
  local picker = Snacks.picker.get({ source = "explorer" })[1]
  local buf = vim.api.nvim_get_current_buf()
  if picker and picker:is_focused() and vim.api.nvim_win_is_valid(picker.main) then
    buf = vim.api.nvim_win_get_buf(picker.main)
  end

  local root = M.resolve(buf)
  if picker and picker:cwd() ~= root then
    picker:set_cwd(root)
    local file = vim.api.nvim_buf_get_name(buf)
    require("snacks.explorer.actions").update(picker, {
      target = file ~= "" and vim.fs.relpath(root, file) ~= nil and file or false,
      refresh = true,
    })
    return
  end

  Snacks.explorer({ cwd = root })
end

return M
