local tarefas = require("config.task_runner")
local M = {}

function M.depurar(arquivo)
  require("languages.dart.runner").preparar(arquivo, false, function(ctx, comando, raiz, alvo, flutter, teste)
    if not tarefas.pronto(ctx, raiz, alvo) then
      return
    end
    if vim.fn.executable(comando[1]) ~= 1 then
      tarefas.avisar(ctx, "SDK indisponível para depuração.")
      return
    end
    local dap = require("dap")
    local nome = flutter and "workspace_flutter" or "workspace_dart"
    local args = { "debug-adapter" }
    if teste and not flutter then
      args[#args + 1] = "--test"
    end
    dap.adapters[nome] = { type = "executable", command = comando[1], args = args }
    dap.run({
      type = nome,
      name = flutter and "Flutter" or "Dart",
      request = "launch",
      program = alvo,
      cwd = raiz,
      toolArgs = flutter and { "--no-pub" } or nil,
    })
  end)
end

return M
