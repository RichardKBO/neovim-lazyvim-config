local tarefas = require("config.task_runner")
local projeto_node = require("languages.javascript.project")
local M = {}

function M.depurar(arquivo)
  local ctx = tarefas.contexto(arquivo, "Node.js - DAP")
  if not ctx then
    return
  end

  local projeto = projeto_node.contexto(arquivo)
  local raiz = projeto.raiz
  local alvo = projeto.typescript and arquivo or projeto_node.entrada(projeto, arquivo)
  if not tarefas.pronto(ctx, raiz, alvo) then
    return
  end

  local args = {}
  if projeto.typescript or projeto.jsx then
    if vim.fn.filereadable(vim.fs.joinpath(raiz, "node_modules", "tsx", "package.json")) ~= 1 then
      tarefas.avisar(ctx, "TSX local não encontrado no projeto.")
      return
    end
    args = { "--import=tsx" }
  end

  local node = vim.fn.exepath("node")
  if node == "" then
    tarefas.avisar(ctx, "Node.js não encontrado no PATH.", vim.log.levels.ERROR)
    return
  end

  local dap = require("dap")
  if not dap.adapters["pwa-node"] then
    tarefas.avisar(ctx, "Adaptador pwa-node não configurado.", vim.log.levels.ERROR)
    return
  end
  if dap.session() then
    tarefas.avisar(ctx, "Encerre a sessão DAP anterior antes de iniciar outra.")
    return
  end

  dap.run({
    type = "pwa-node",
    request = "launch",
    name = projeto.nome .. " - " .. vim.fs.basename(alvo),
    program = alvo,
    cwd = raiz,
    runtimeExecutable = node,
    runtimeArgs = args,
    sourceMaps = true,
    skipFiles = { "<node_internals>/**", "**/node_modules/**" },
    resolveSourceMapLocations = { raiz .. "/**", "!**/node_modules/**" },
  })
end

return M
