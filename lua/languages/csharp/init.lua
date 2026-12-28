-- ========================================
-- C# - INICIALIZACAO MODULAR
-- ========================================
-- Roslyn LSP gerenciado pelo LazyVim.
-- Diagnosticos inline configurados
-- exclusivamente para C#.

local M = {}

function M.configurar_lsp()
  vim.lsp.config("roslyn", {
    cmd = {
      vim.fn.expand("~/.dotnet/tools/roslyn-language-server"),
      "--stdio",
    },

    filetypes = {
      "cs",
    },

    root_markers = {
      "*.sln",
      "*.slnx",
      "*.csproj",
      "global.json",
    },
  })
end

function M.setup()
  require("languages.csharp.diagnostics").setup()
  vim.lsp.enable("roslyn")
end

return M
