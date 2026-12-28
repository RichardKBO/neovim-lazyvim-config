return {
  {
    "neovim/nvim-lspconfig",
    opts = {
      servers = {
        gopls = { mason = false },
      },
    },
  },
  {
    "mason-org/mason.nvim",
    opts = function(_, opts)
      if vim.fn.executable("dlv") == 1 then
        opts.ensure_installed = vim.tbl_filter(function(package)
          return package ~= "delve"
        end, opts.ensure_installed or {})
      end
    end,
  },
}
