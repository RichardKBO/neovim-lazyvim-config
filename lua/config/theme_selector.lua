local M = {}

local arquivo_preferencia = vim.fn.stdpath("config") .. "/tema-atual.json"

-- ========================================
-- CATALOGO DE TEMAS
-- Somente temas e variantes escuras
-- ========================================

local temas = {
  { nome = "Retrobox", tema = "retrobox" },
  { nome = "Catppuccin Mocha Vivid", tema = "catppuccin-mocha-vivid" },
  { nome = "Dracula Vivid", tema = "dracula-vivid" },
  { nome = "Flexoki Dark Vivid", tema = "flexoki-dark-vivid" },
  { nome = "Gas Plasma Vivid", tema = "gas-plasma-vivid" },
  { nome = "Solarized Osaka Vivid", tema = "solarized-osaka-vivid" },
  {
    nome = "Visual Studio 2019 Vivid (Equilibrado)",
    tema = "visual-studio-2019-vivid",
  },
  {
    nome = "Visual Studio 2019 Vivid (Quente / Gruvbox)",
    tema = "visual-studio-2019-vivid-gruvbox",
  },
  { nome = "Synthwave '84 High Contrast", tema = "synthwave84-high-contrast" },
  {
    nome = "Gruvbox Dark Hard",
    tema = "gruvbox-material",
    contraste = "hard",
    paleta = "original",
  },
}

-- ========================================
-- PREVIEW DE CODIGO
-- ========================================

local codigo_preview = [=[
#include <iostream>
#include <vector>
#include <string>

class Produto {
private:
    std::string nome;
    double preco;

public:
    Produto(std::string nome, double preco)
        : nome(nome), preco(preco) {}

    [[nodiscard]] double obterPreco() const {
        return preco;
    }

    void exibir() const {
        std::cout << nome << ": " << preco << "\n";
    }
};

int main() {
    std::vector<int> numeros{2, 4, 6, 8};

    for (const int numero : numeros) {
        if (numero % 2 == 0) {
            std::cout << numero << "\n";
        }
    }

    return 0;
}
]=]

-- ========================================
-- LOCALIZAR TEMA
-- ========================================

local function encontrar_tema(nome)
  if nome == "Gruvbox Original Hard" then
    nome = "Gruvbox Dark Hard"
  end

  for _, item in ipairs(temas) do
    if item.nome == nome then
      return item
    end
  end

  return nil
end

local function nome_tema_atual()
  for _, item in ipairs(temas) do
    if item.tema == vim.g.colors_name then
      return item.nome
    end
  end

  return vim.g.neovim_tema_atual or temas[1].nome
end

local function aplicar_transparencia()
  local transparencia = vim.g.neovim_transparencia == true

  if transparencia then
    for _, group in ipairs({
      "Normal",
      "NormalNC",
      "NormalSB",
      "CursorLine",
      "CursorLineNr",
      "LineNr",
      "SignColumn",
      "EndOfBuffer",
      "WinSeparator",
      "NeoTreeNormal",
      "NeoTreeNormalNC",
      "NvimTreeNormal",
      "NvimTreeNormalNC",
    }) do
      local highlights = vim.api.nvim_get_hl(0, { name = group, link = false })
      highlights.bg = "NONE"
      vim.api.nvim_set_hl(0, group, highlights)
    end
  end

  -- Snacks maps its picker surfaces to NormalFloat; use Normal only in transparent mode.
  local picker_background = transparencia and "Normal" or "NormalFloat"
  for _, group in ipairs({
    "SnacksPicker",
    "SnacksPickerBox",
    "SnacksPickerInput",
    "SnacksPickerList",
    "SnacksPickerPreview",
  }) do
    vim.api.nvim_set_hl(0, group, { link = picker_background })
  end
end

-- ========================================
-- APLICAR TEMA
-- Sem salvar automaticamente
-- ========================================

local function aplicar_tema(escolha, notificar)
  local ok, erro = pcall(function()
    vim.o.background = "dark"

    if escolha.tema == "gruvbox-material" then
      vim.g.gruvbox_material_background = escolha.contraste or "hard"
      vim.g.gruvbox_material_foreground = escolha.paleta or "original"

      vim.cmd.colorscheme("gruvbox-material")
    else
      vim.cmd.colorscheme(escolha.tema)
    end

    aplicar_transparencia()
  end)

  if ok then
    vim.g.neovim_tema_atual = escolha.nome
  end

  if not ok and notificar then
    vim.notify("Erro ao aplicar tema: " .. tostring(erro), vim.log.levels.ERROR)
  end

  return ok
end

-- ========================================
-- CAPTURAR ESTADO ANTERIOR
-- ========================================

local function capturar_estado()
  return {
    tema = nome_tema_atual(),
    fundo = vim.o.background,
    contraste = vim.g.gruvbox_material_background,
    paleta = vim.g.gruvbox_material_foreground,
  }
end

-- ========================================
-- RESTAURAR ESTADO ANTERIOR
-- Quando cancelar o seletor
-- ========================================

local function restaurar_estado(estado)
  local escolha = encontrar_tema(estado.tema) or temas[1]
  local ok = aplicar_tema(escolha, true)

  if ok then
    vim.o.background = estado.fundo
    vim.g.gruvbox_material_background = estado.contraste
    vim.g.gruvbox_material_foreground = estado.paleta
  end
end

-- ========================================
-- SALVAR PREFERENCIA
-- Somente quando confirmar com Enter
-- ========================================

local function salvar_preferencia(escolha)
  local conteudo = vim.json.encode({
    nome = escolha.nome,
  })

  local ok, resultado = pcall(vim.fn.writefile, { conteudo }, arquivo_preferencia)

  if not ok or resultado ~= 0 then
    vim.notify("Nao foi possivel salvar a preferencia.", vim.log.levels.ERROR)
    return false
  end

  return true
end

-- ========================================
-- CARREGAR PREFERENCIA SALVA
-- ========================================

local function carregar_preferencia()
  if vim.fn.filereadable(arquivo_preferencia) ~= 1 then
    return nil
  end

  local ok, linhas = pcall(vim.fn.readfile, arquivo_preferencia)

  if not ok or #linhas == 0 then
    return nil
  end

  local sucesso, dados = pcall(vim.json.decode, table.concat(linhas, "\n"))

  if not sucesso or type(dados) ~= "table" then
    return nil
  end

  return encontrar_tema(dados.nome)
end

-- ========================================
-- RESTAURAR TEMA NA INICIALIZACAO
-- ========================================

local function restaurar_tema()
  local escolha = carregar_preferencia() or temas[1]

  if not aplicar_tema(escolha, false) then
    aplicar_tema(temas[1], true)
  end
end

-- ========================================
-- SELETOR DE TEMAS
-- Snacks Picker com preview em tempo real
-- ========================================

function M.abrir()
  local estado_anterior = capturar_estado()
  local confirmado = false
  local ultima_previa = nil

  local itens = {}

  for _, tema in ipairs(temas) do
    table.insert(itens, {
      text = tema.nome,
      preview = {
        text = codigo_preview,
        ft = "cpp",
        loc = false,
      },
    })
  end

  Snacks.picker({
    title = "Selecionar tema",
    prompt = "Pesquisar tema: ",
    items = itens,
    format = "text",
    preview = "preview",

    layout = {
      preset = "default",
    },

    -- Atualizar a visualizacao ao mudar a selecao.
    on_change = function(_, item)
      if not item then
        return
      end

      local escolha = encontrar_tema(item.text)

      if not escolha or ultima_previa == escolha.nome then
        return
      end

      ultima_previa = escolha.nome
      aplicar_tema(escolha, false)
    end,

    -- Enter: aplicar e salvar definitivamente.
    confirm = function(picker, item)
      if not item then
        return
      end

      local escolha = encontrar_tema(item.text)

      if not escolha then
        return
      end

      if not aplicar_tema(escolha, true) then
        return
      end

      if not salvar_preferencia(escolha) then
        return
      end

      confirmado = true
      picker:close()

      vim.notify("Tema salvo: " .. escolha.nome, vim.log.levels.INFO)
    end,

    -- Esc: cancelar e restaurar o tema anterior.
    on_close = function()
      if not confirmado then
        restaurar_estado(estado_anterior)
      end
    end,
  })
end

-- ========================================
-- CONFIGURACAO DO SELETOR
-- ========================================

function M.setup()
  if vim.g.neovim_transparencia == nil then
    vim.g.neovim_transparencia = true
  end

  vim.api.nvim_create_autocmd("ColorScheme", {
    group = vim.api.nvim_create_augroup("NeovimThemeTransparency", { clear = true }),
    callback = aplicar_transparencia,
  })

  vim.api.nvim_create_user_command("Temas", function()
    M.abrir()
  end, {
    desc = "Selecionar tema com preview",
  })

  vim.api.nvim_create_user_command("AlternarTransparencia", function()
    local transparencia_anterior = vim.g.neovim_transparencia == true
    vim.g.neovim_transparencia = not transparencia_anterior
    local escolha = encontrar_tema(nome_tema_atual()) or temas[1]

    if aplicar_tema(escolha, true) then
      vim.notify(
        "Transparencia do fundo " .. (vim.g.neovim_transparencia and "ativada." or "desativada."),
        vim.log.levels.INFO
      )
    else
      vim.g.neovim_transparencia = transparencia_anterior
    end
  end, {
    desc = "Alternar transparencia do fundo do Neovim",
  })

  vim.keymap.set("n", "<leader>ut", function()
    M.abrir()
  end, {
    desc = "Selecionar tema com preview",
  })

  -- Restaurar o ultimo tema ao iniciar o Neovim.
  if vim.v.vim_did_enter == 1 then
    vim.schedule(restaurar_tema)
  else
    vim.api.nvim_create_autocmd("VimEnter", {
      once = true,
      callback = function()
        vim.schedule(restaurar_tema)
      end,
    })
  end
end

return M
