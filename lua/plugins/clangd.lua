-- Integracao do clangd com o LazyVim.
-- A ativacao do LSP continua em languages/cpp/lsp.lua.
-- Configurar marcadores no nvim-lspconfig para evitar
-- que o LazyVim substitua nossa deteccao de projetos CMake.

return {
  {
    "neovim/nvim-lspconfig",

    opts = function(_, opts)
      opts.servers = opts.servers or {}

      local clangd = opts.servers.clangd

      if clangd == false then
        return
      end

      if type(clangd) ~= "table" then
        clangd = {}
      end

      local configuracao = vim.lsp.config.clangd or {}

      local marcadores = vim.deepcopy(
        clangd.root_markers
          or configuracao.root_markers
          or {
            "compile_commands.json",
            "compile_flags.txt",
            "Makefile",
            "meson.build",
            "build.ninja",
            ".git",
          }
      )

      -- Reconhecer projetos CMake pelo arquivo atual.
      if not vim.tbl_contains(marcadores, "CMakeLists.txt") then
        table.insert(marcadores, 1, "CMakeLists.txt")
      end

      clangd.root_markers = marcadores
      if type(clangd.cmd) == "table" then
        local consulta_configurada = false
        for i, arg in ipairs(clangd.cmd) do
          if arg == "--function-arg-placeholders" then
            clangd.cmd[i] = "--function-arg-placeholders=1"
          end
          if arg == "--query-driver" or arg:match("^%-%-query%-driver=") then
            consulta_configurada = true
          end
        end
        if not consulta_configurada and vim.fn.executable("/usr/bin/g++") == 1 then
          table.insert(clangd.cmd, "--query-driver=/usr/bin/g++,/usr/bin/c++")
        end
      end
      opts.servers.clangd = clangd
    end,
  },
}
