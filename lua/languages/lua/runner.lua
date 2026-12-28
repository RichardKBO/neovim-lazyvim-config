local tarefas = require("config.task_runner")
local M = {}

function M.executar(arquivo)
  local ctx = tarefas.contexto(arquivo, "Lua")
  if not ctx then
    return
  end
  local raiz = vim.fs.root(arquivo, { "main.lua", ".luarc.json", ".luarc.jsonc" }) or ctx.pasta
  local entrada = vim.fs.joinpath(raiz, "main.lua")
  local alvo = vim.fn.filereadable(entrada) == 1 and entrada or arquivo
  tarefas.terminal(ctx, { "lua", alvo }, raiz, alvo)
end

return M
