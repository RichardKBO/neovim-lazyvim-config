-- Paleta Synthwave84 High Contrast do Zed, de DROO (synthwave84-zed 0.3.0).
vim.o.background = "dark"
vim.cmd.highlight("clear")
vim.g.colors_name = "synthwave84-high-contrast"

local bg = "#1f1a2a"
local panel = "#1a1420"
local line = "#251f30"
local selection = "#5a4b7a"
local fg = "#ffffff"
local border = "#6b74b8"
local muted = "#8f8d95"
local pink = "#ff6bd6"
local yellow = "#ffdc00"
local green = "#5fffaf"
local cyan = "#00f5f0"
local diagnostic_cyan = "#00e5ff"
local coral = "#ff6b5d"
local red = "#ff2030"

local highlights = {
  Normal = { fg = fg, bg = bg },
  NormalFloat = { fg = fg, bg = panel },
  FloatBorder = { fg = border, bg = panel },
  FloatTitle = { fg = pink, bg = panel, bold = true },
  CursorLine = { bg = line },
  CursorLineNr = { fg = fg, bold = true },
  LineNr = { fg = muted },
  SignColumn = { link = "Normal" },
  WinSeparator = { fg = border },
  StatusLine = { fg = fg, bg = panel },
  StatusLineNC = { fg = muted, bg = panel },
  Visual = { bg = selection },
  Search = { fg = bg, bg = pink },
  CurSearch = { fg = bg, bg = yellow, bold = true },
  IncSearch = { link = "CurSearch" },
  Pmenu = { link = "NormalFloat" },
  PmenuSel = { fg = fg, bg = selection },
  PmenuSbar = { bg = line },
  PmenuThumb = { bg = border },
  NonText = { fg = muted },
  MatchParen = { fg = cyan, bg = selection, bold = true },
  Comment = { fg = "#9da5d5", italic = true },
  Constant = { fg = coral },
  String = { fg = "#ff7700" },
  Number = { link = "Constant" },
  Boolean = { fg = coral, bold = true },
  Identifier = { fg = pink },
  Function = { fg = cyan },
  Statement = { fg = yellow },
  Operator = { link = "Statement" },
  PreProc = { fg = pink },
  Type = { fg = pink },
  Special = { fg = green },
  Delimiter = { fg = fg },
  Title = { fg = cyan, bold = true },
  DiagnosticError = { fg = red },
  DiagnosticWarn = { fg = yellow },
  DiagnosticInfo = { fg = diagnostic_cyan },
  DiagnosticHint = { link = "DiagnosticInfo" },
  Added = { fg = green },
  Changed = { fg = yellow },
  Removed = { fg = red },
  ["@variable"] = { link = "Identifier" },
  ["@variable.parameter"] = { fg = coral, italic = true },
  ["@variable.member"] = { link = "Identifier" },
  ["@property"] = { link = "Identifier" },
  ["@constructor"] = { link = "Function" },
  ["@tag"] = { link = "Type" },
  ["@tag.attribute"] = { link = "Statement" },
  ["@punctuation.special"] = { link = "Statement" },
  ["@string.escape"] = { link = "Special" },
  ["@string.regexp"] = { link = "Special" },
}

for name, definition in pairs(highlights) do
  vim.api.nvim_set_hl(0, name, definition)
end
