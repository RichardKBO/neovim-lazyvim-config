local tarefas = require("config.task_runner")
local projeto_node = require("languages.javascript.project")
local M = {}

function M.executar(arquivo, acao)
  local ctx = tarefas.contexto(arquivo, "Node.js")
  if not ctx then
    return
  end
  local projeto = projeto_node.contexto(arquivo)
  ctx.nome = projeto.nome
  if not tarefas.pronto(ctx, projeto.raiz) then
    return
  end

  local scripts = projeto.scripts
  if acao == "testar" then
    if type(scripts.test) ~= "string" or vim.trim(scripts.test) == "" then
      tarefas.avisar(ctx, "O package.json não declara um script test.")
      return
    end
    tarefas.terminal(ctx, { "npm", "run", "test" }, projeto.raiz, arquivo)
    return
  end

  if not projeto.typescript or projeto.jsx then
    local opcoes = vim.tbl_filter(function(nome)
      return type(scripts[nome]) == "string" and vim.trim(scripts[nome]) ~= ""
    end, { "start", "dev" })
    if #opcoes > 0 then
      tarefas.escolher(ctx, opcoes, "Script do package.json", function(nome)
        tarefas.terminal(ctx, { "npm", "run", nome }, projeto.raiz, arquivo)
      end)
      return
    end
  end

  local alvo = projeto.typescript and arquivo or projeto_node.entrada(projeto, arquivo)
  local executavel = "node"
  if projeto.typescript or projeto.jsx then
    executavel = vim.fs.joinpath(projeto.raiz, "node_modules", ".bin", "tsx")
    if vim.fn.executable(executavel) ~= 1 then
      tarefas.avisar(ctx, "TSX local não encontrado. O projeto precisa declarar e instalar tsx.")
      return
    end
  end
  tarefas.terminal(ctx, { executavel, alvo }, projeto.raiz, alvo)
end

return M
