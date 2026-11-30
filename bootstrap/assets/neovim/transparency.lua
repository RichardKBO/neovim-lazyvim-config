local M = {}

-- Fundos que acompanham o terminal. Nao incluir selecao, diagnosticos,
-- titulos do Picker, MilliSplash_* ou lualine_* nesta lista.
local groups = {
  "Normal",
  "NormalNC",
  "EndOfBuffer",
  "SignColumn",
  "LineNr",
  "FoldColumn",
  "StatusLine",
  "StatusLineNC",
  "VertSplit",
  "NormalFloat",
  "FloatBorder",
  "LspInlayHint",
  "SnacksDashboardNormal",
  "SnacksNormal",
  "SnacksNormalNC",
  "SnacksPicker",
  "SnacksPickerBox",
  "SnacksPickerInput",
  "SnacksPickerList",
  "SnacksPickerPreview",
}

local pending = false

local function get(name, link)
  local hl = vim.api.nvim_get_hl(0, { name = name, link = true, create = false })
  local seen = {}
  -- Resolver links globais sem os remapeamentos de winhighlight da janela atual.
  while not link and hl.link and not seen[hl.link] do
    seen[hl.link] = true
    hl = vim.api.nvim_get_hl(0, { name = hl.link, link = true, create = false })
  end
  return hl
end

local function kitty_statusline(name)
  return vim.env.NVIM_STATUSLINE_STYLE == "bubbles_lego" and (name == "StatusLine" or name == "StatusLineNC")
end

local function reversed(hl)
  return hl.reverse or (hl.cterm and hl.cterm.reverse)
end

local function kitty_attributes(hl)
  local attrs = { reverse = false, fg = hl.fg or "#d0d0d0" }
  if hl.cterm then
    attrs.cterm = vim.tbl_extend("force", hl.cterm, { reverse = false })
  end
  return attrs
end

function M.apply()
  for _, name in ipairs(groups) do
    local raw = get(name, true)
    -- Nao criar grupos antes do Snacks: isso impediria seus links default.
    if next(raw) then
      local hl = get(name, false)
      local kitty = kitty_statusline(name)
      if hl.bg ~= nil or hl.ctermbg ~= nil or (kitty and (reversed(hl) or not hl.fg)) then
        if raw.link then
          -- So materializar links opacos; preservar todos os atributos herdados.
          hl.bg, hl.ctermbg = nil, nil
          if kitty then
            hl = vim.tbl_extend("force", hl, kitty_attributes(hl))
          end
          vim.api.nvim_set_hl(0, name, hl)
        else
          -- Alteracao parcial: nao substituir cores, estilos ou atributos cterm.
          vim.cmd("highlight " .. name .. " guibg=NONE ctermbg=NONE")
          if kitty then
            vim.api.nvim_set_hl(0, name, vim.tbl_extend("force", kitty_attributes(hl), { update = true }))
          end
        end
      end
    end
  end
end

-- Verificacao sem efeitos colaterais, compartilhada pelo comando e testes.
function M.check()
  local failures = {}
  for _, name in ipairs(groups) do
    local hl = get(name, false)
    if hl.bg ~= nil or hl.ctermbg ~= nil or (kitty_statusline(name) and reversed(hl)) then
      failures[#failures + 1] = name
    end
  end
  return failures
end

local function schedule()
  if pending then
    return
  end
  pending = true
  vim.schedule(function()
    pending = false
    M.apply()
  end)
end

function M.setup()
  -- Recarregar este modulo/entrypoint nao acumula autocmds ou comandos.
  local group = vim.api.nvim_create_augroup("TransparenciaTemas", { clear = true })
  vim.api.nvim_create_autocmd({ "ColorScheme", "VimEnter" }, {
    group = group,
    callback = schedule,
    desc = "Reaplicar fundos transparentes depois do tema",
  })
  vim.api.nvim_create_autocmd("User", {
    group = group,
    pattern = { "VeryLazy", "LazyVimStarted", "SnacksDashboardOpened", "SnacksDashboardUpdatePost" },
    callback = schedule,
    desc = "Sincronizar transparencia com LazyVim e Snacks",
  })
  vim.api.nvim_create_autocmd("SafeState", {
    group = group,
    callback = M.apply,
    desc = "Corrigir sobrescritas tardias somente quando o Neovim estiver ocioso",
  })
  vim.api.nvim_create_user_command("TransparenciaCheck", function()
    local failures = M.check()
    vim.notify(
      #failures == 0 and "Transparencia OK" or "Fundos opacos: " .. table.concat(failures, ", "),
      #failures == 0 and vim.log.levels.INFO or vim.log.levels.ERROR
    )
  end, { desc = "Verificar os fundos gerenciados pela transparencia", force = true })
  M.apply()
  schedule()
end

return M
