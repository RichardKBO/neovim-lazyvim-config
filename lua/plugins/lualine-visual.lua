-- ========================================
-- LUALINE - ESTILO TAKUYA
-- ========================================
-- Layout limpo baseado no LazyVim.
-- Cores dinamicas conforme o tema ativo.
-- Separadores Powerline.
--
-- Configuracao global para todas as
-- linguagens, no GNOME Terminal e Kitty.
-- ========================================

-- ========================================
-- TROUBLE - STATUSLINE MINIMALISTA
-- ========================================
-- Oculta apenas os simbolos do Trouble
-- na Lualine, como "main".
--
-- Preserva o plugin Trouble e suas
-- funcionalidades de navegacao.
--
-- Esta opcao precisa estar definida
-- antes do carregamento da Lualine.

vim.g.trouble_lualine = false

return {
  {
    "nvim-lualine/lualine.nvim",

    opts = function(_, opts)
      opts.options = opts.options or {}
      opts.sections = opts.sections or {}

      -- ====================================
      -- TEMA DINAMICO
      -- ====================================
      -- Acompanha o colorscheme ativo.
      --
      -- Takuya, Retrobox, Dracula, Gruvbox
      -- e demais temas selecionados.
      --
      -- Mantem o layout Powerline.

      opts.options.theme = "auto"
      opts.options.icons_enabled = true

      -- ====================================
      -- SEPARADORES POWERLINE
      -- ====================================

      opts.options.component_separators = {
        left = "",
        right = "",
      }

      opts.options.section_separators = {
        left = "",
        right = "",
      }

      -- ====================================
      -- CAMINHO DO ARQUIVO
      -- ====================================
      -- Preserva os componentes originais
      -- e personaliza o caminho do arquivo.

      local componentes = opts.sections.lualine_c

      if type(componentes) == "table" and #componentes >= 4 then
        local LazyVim = require("lazyvim.util")

        componentes[4] = {
          LazyVim.lualine.pretty_path({
            length = 0,
            relative = "cwd",
            modified_hl = "MatchParen",
            directory_hl = "",
            filename_hl = "Bold",
            modified_sign = "",
            readonly_icon = " 󰌾 ",
          }),
        }

        -- Remove apenas a exibicao
        -- redundante da raiz do projeto.
        -- Nao modifica o cwd real.

        table.remove(componentes, 1)
      end

      -- ====================================
      -- COMPONENTES PRESERVADOS
      -- ====================================
      --
      -- lualine_a: Modo completo.
      -- lualine_b: Branch Git.
      -- lualine_c: Diagnosticos e arquivo.
      -- lualine_x: DAP, Noice, Git e Java.
      -- lualine_y: Progresso e posicao.
      -- lualine_z: Relogio.
      --
      -- ====================================
      -- SEGURANCA
      -- ====================================
      --
      -- Nao substitui o init do LazyVim.
      -- Nao modifica plugins originais.
      -- Nao desinstala o Trouble.
      -- Nao altera atalhos ou runners.
      -- Nao modifica Kitty ou GNOME.
    end,
  },
}
