return {
  {
    "LazyVim/LazyVim",
    opts = {
      colorscheme = "retrobox",
    },
  },

  {
    "sainnhe/gruvbox-material",
    lazy = false,
    priority = 1000,
    init = function()
      vim.g.gruvbox_material_background = "hard"
      vim.g.gruvbox_material_statusline_style = "mix"
      vim.g.gruvbox_material_foreground = "original"
    end,
  },

  {
    "craftzdog/solarized-osaka.nvim",
    lazy = false,
    priority = 1000,
    commit = "a21176efde15fab21fabda0bf2ba123ed6d7332d",
    opts = {
      style = "vivid",
      -- Keep the theme's own background; COSMIC Terminal supplies opacity.
      transparent = false,
    },
  },
}
