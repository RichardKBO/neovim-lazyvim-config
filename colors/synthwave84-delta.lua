-- Paleta Synthwave84 Delta do Zed, de DROO (synthwave84-zed 0.3.0).
vim.o.background = "dark"
vim.cmd.highlight("clear")
vim.g.colors_name = "synthwave84-delta"

local bg = "#2b2233"
local panel = "#251d2b"
local line = "#352a3f"
local selection = "#492949"
local fg = "#efeffd"
local border = "#925393"
local muted = "#8b7f92"
local pink = "#ff67d4"
local lavender = "#d598ff"
local yellow = "#edff98"
local green = "#c0ff98"
local cyan = "#98fffb"
local red = "#ff98b3"
local peach = "#ffd298"

local highlights = {
  Normal = { fg = fg, bg = bg },
  NormalFloat = { fg = fg, bg = panel },
  FloatBorder = { fg = border, bg = panel },
  FloatTitle = { fg = pink, bg = panel, bold = true },
  CursorLine = { bg = line },
  CursorLineNr = { fg = pink, bold = true },
  LineNr = { fg = muted },
  SignColumn = { link = "Normal" },
  WinSeparator = { fg = border },
  StatusLine = { fg = fg, bg = panel },
  StatusLineNC = { fg = muted, bg = panel },
  Visual = { bg = selection },
  Search = { fg = bg, bg = yellow },
  CurSearch = { fg = bg, bg = green, bold = true },
  IncSearch = { link = "CurSearch" },
  Pmenu = { link = "NormalFloat" },
  PmenuSel = { fg = fg, bg = selection },
  PmenuSbar = { bg = line },
  PmenuThumb = { bg = border },
  NonText = { fg = muted },
  MatchParen = { fg = cyan, bg = selection, bold = true },
  Comment = { fg = "#a562a6", italic = true },
  Constant = { fg = red },
  String = { fg = lavender },
  Number = { fg = cyan },
  Boolean = { fg = cyan, bold = true },
  Identifier = { fg = fg },
  Function = { fg = yellow },
  Statement = { fg = pink },
  Operator = { fg = pink },
  PreProc = { fg = pink },
  Type = { fg = green },
  Special = { fg = green },
  Delimiter = { fg = fg },
  Title = { fg = green, bold = true },
  DiagnosticError = { fg = red },
  DiagnosticWarn = { fg = pink },
  DiagnosticInfo = { fg = cyan },
  DiagnosticHint = { fg = cyan },
  Added = { fg = green },
  Changed = { fg = pink },
  Removed = { fg = red },
  ["@variable"] = { link = "Identifier" },
  ["@variable.parameter"] = { fg = peach, italic = true },
  ["@variable.member"] = { link = "Identifier" },
  ["@property"] = { link = "Identifier" },
  ["@constructor"] = { link = "Function" },
  ["@tag"] = { fg = pink },
  ["@tag.attribute"] = { fg = pink },
  ["@punctuation.special"] = { fg = pink },
  ["@string.escape"] = { fg = green },
  ["@string.regexp"] = { fg = green },
}

for name, definition in pairs(highlights) do
  vim.api.nvim_set_hl(0, name, definition)
end
