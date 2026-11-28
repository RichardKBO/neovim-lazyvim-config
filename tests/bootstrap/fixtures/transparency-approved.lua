-- Executar da raiz: nvim --headless -u NONE -i NONE -l tests/transparency.lua
local root = vim.fn.getcwd()
local temp = vim.fn.tempname()
for _, name in ipairs({ "cache", "state", "data" }) do
  vim.env["XDG_" .. name:upper() .. "_HOME"] = temp .. "/" .. name
end
vim.opt.rtp:prepend(root)
local policy = require("config.transparency")
local function hl(name)
  return vim.api.nvim_get_hl(0, { name = name, link = false, create = false })
end
local function same(actual, expected, message)
  assert(vim.deep_equal(actual, expected), message .. "\n" .. vim.inspect({ actual = actual, expected = expected }))
end
local opaque = { fg = "#aabbcc", bg = "#123456", ctermfg = 7, ctermbg = 4, italic = true, undercurl = true, sp = "#dd5566" }
local preserved = { fg = "#ffcc88", bg = "#334455", bold = true }
vim.api.nvim_set_hl(0, "Normal", opaque)
vim.api.nvim_set_hl(0, "NormalFloat", opaque)
for _, name in ipairs({ "NormalNC", "FloatBorder", "SnacksPickerPreview" }) do
  vim.api.nvim_set_hl(0, name, opaque)
end
vim.api.nvim_set_hl(0, "SnacksDashboardNormal", { link = "Normal" })
vim.api.nvim_set_hl(0, "SnacksPicker", opaque)
vim.api.nvim_set_hl(0, "SnacksPickerList", { link = "SnacksPicker" })
vim.api.nvim_set_hl(0, "TestOpaque", opaque)
vim.api.nvim_set_hl(0, "SnacksPickerInput", { link = "TestOpaque" })
vim.api.nvim_set_hl(0, "TestClear", { fg = "#aabbcc", bold = true })
vim.api.nvim_set_hl(0, "SnacksPickerBox", { link = "TestClear" })
for _, name in ipairs({ "String", "DiagnosticError", "SnacksPickerListCursorLine", "SnacksPickerBorder", "SnacksPickerTitle", "lualine_a_normal", "lualine_c_normal", "MilliSplash_test" }) do
  vim.api.nvim_set_hl(0, name, preserved)
end
local before = hl("Normal")
local inherited = hl("SnacksPickerInput")
local untouched = {}
for _, name in ipairs({ "String", "DiagnosticError", "SnacksPickerListCursorLine", "SnacksPickerBorder", "SnacksPickerTitle", "lualine_a_normal", "lualine_c_normal", "MilliSplash_test" }) do
  untouched[name] = hl(name)
end
assert(#policy.check() > 0, "A verificacao precisa detectar os fundos opacos")
policy.setup()
vim.wait(100, function() return #policy.check() == 0 end)
same(policy.check(), {}, "Fundos ainda opacos")
local function transparent_surfaces()
  -- Expectativas independentes de check(): remover um grupo da politica falha aqui.
  for _, name in ipairs({ "Normal", "NormalNC", "NormalFloat", "FloatBorder", "SnacksDashboardNormal", "SnacksPicker", "SnacksPickerBox", "SnacksPickerInput", "SnacksPickerList", "SnacksPickerPreview" }) do
    same(hl(name).bg, nil, name .. " manteve fundo GUI")
    same(hl(name).ctermbg, nil, name .. " manteve fundo cterm")
  end
end
transparent_surfaces()
before.bg, before.ctermbg = nil, nil
inherited.bg, inherited.ctermbg = nil, nil
same(hl("Normal"), before, "Atributos do editor alterados")
same(hl("SnacksPickerInput"), inherited, "Atributos herdados perdidos")
same(vim.api.nvim_get_hl(0, { name = "SnacksPickerBox" }), { link = "TestClear" }, "Link transparente alterado")
for name, expected in pairs(untouched) do same(hl(name), expected, name .. " foi alterado") end
same(hl("SnacksNormalNC"), {}, "Grupo ausente criado antes do plugin")
local count = #vim.api.nvim_get_autocmds({ group = "TransparenciaTemas" })
policy.setup()
same(#vim.api.nvim_get_autocmds({ group = "TransparenciaTemas" }), count, "Callbacks duplicados")
vim.wait(100, function() return false end)
local real_apply, applications = policy.apply, 0
policy.apply = function() applications = applications + 1; return real_apply() end
for _, event in ipairs({ "ColorScheme", "VimEnter" }) do
  vim.api.nvim_exec_autocmds(event, {})
end
for _, pattern in ipairs({ "VeryLazy", "LazyVimStarted", "SnacksDashboardOpened", "SnacksDashboardUpdatePost" }) do
  vim.api.nvim_exec_autocmds("User", { pattern = pattern })
end
vim.wait(100, function() return applications > 0 end)
same(applications, 1, "Eventos consecutivos nao foram agrupados")
for _, name in ipairs({ "Normal", "SnacksDashboardNormal", "SnacksPickerList" }) do
  vim.api.nvim_set_hl(0, name, opaque)
end
assert(#policy.check() >= 3, "Sobrescrita tardia nao detectada")
vim.api.nvim_exec_autocmds("SafeState", {})
same(policy.check(), {}, "Sobrescrita tardia nao corrigida")
transparent_surfaces()
local writes, set_hl, cmd = 0, vim.api.nvim_set_hl, vim.cmd
vim.api.nvim_set_hl = function(...) writes = writes + 1; return set_hl(...) end
vim.cmd = function(...) writes = writes + 1; return cmd(...) end
policy.apply()
policy.apply()
vim.api.nvim_set_hl = set_hl
vim.cmd = cmd
same(writes, 0, "Aplicacao sem mudancas reescreveu highlights")
local style = vim.env.NVIM_STATUSLINE_STYLE
vim.env.NVIM_STATUSLINE_STYLE = "bubbles_lego"
vim.api.nvim_set_hl(0, "StatusLine", {
  fg = "#abcdef", bg = "#123456", reverse = true, italic = true, cterm = { reverse = true, italic = true },
})
policy.apply()
same(hl("StatusLine"), { fg = 0xabcdef, italic = true, cterm = { italic = true } }, "Regra do Kitty alterou outros atributos")
vim.env.NVIM_STATUSLINE_STYLE = style
for name, expected in pairs(untouched) do same(hl(name), expected, name .. " mudou depois dos eventos") end
print("Transparencia: atributos, links, eventos, sobrescrita tardia e idempotencia OK")
