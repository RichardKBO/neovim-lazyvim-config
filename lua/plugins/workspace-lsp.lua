return {
  "neovim/nvim-lspconfig",
  opts = function(_, opts)
    for _, linguagem in ipairs({ "web", "dart", "elixir", "zig", "sql" }) do
      for nome, config in pairs(require("languages." .. linguagem .. ".lsp")) do
        opts.servers[nome] = config
      end
    end
  end,
}
