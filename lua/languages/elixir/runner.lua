local tarefas = require("config.task_runner")
local runtime = require("languages.elixir.runtime")
local M = {}

local function iniciar(ctx, comando, argumentos, raiz, alvo)
  local args, env
  if runtime.projeto(raiz) and vim.fn.executable("mise") == 1 then
    args = { "mise", "exec", "--", comando }
  else
    local elixir = runtime.executavel("elixir", comando)
    local erl = runtime.executavel("erlang", "erl")
    args = { elixir or comando }
    if elixir and erl then
      env = { PATH = vim.fs.dirname(elixir) .. ":" .. vim.fs.dirname(erl) .. ":" .. vim.env.PATH }
    end
  end
  vim.list_extend(args, argumentos)
  tarefas.terminal(ctx, args, raiz, alvo, env)
end

function M.executar(arquivo, testar)
  local ctx = tarefas.contexto(arquivo, "Elixir")
  if not ctx then
    return
  end
  local manifesto = vim.fs.find("mix.exs", { path = ctx.pasta, upward = true })[1]
  local raiz = manifesto and vim.fs.dirname(manifesto)
  if not tarefas.pronto(ctx, raiz) then
    return
  end
  if testar or vim.endswith(arquivo, "_test.exs") then
    if not raiz then
      tarefas.avisar(ctx, "Abra um projeto Mix para executar testes.")
      return
    end
    local args = vim.endswith(arquivo, "_test.exs") and { "test", arquivo } or { "test" }
    iniciar(ctx, "mix", args, raiz, arquivo)
  elseif vim.endswith(arquivo, ".exs") and arquivo ~= manifesto then
    iniciar(ctx, raiz and "mix" or "elixir", raiz and { "run", arquivo } or { arquivo }, raiz or ctx.pasta, arquivo)
  elseif raiz then
    local scripts, pasta = {}, vim.fs.joinpath(raiz, "scripts")
    if vim.fn.isdirectory(pasta) == 1 then
      for nome, tipo in vim.fs.dir(pasta) do
        if tipo == "file" and vim.endswith(nome, ".exs") then
          scripts[#scripts + 1] = vim.fs.joinpath(pasta, nome)
        end
      end
    end
    table.sort(scripts)
    if #scripts == 0 then
      iniciar(ctx, "mix", { "run" }, raiz, arquivo)
      return
    end
    tarefas.escolher(ctx, scripts, "Script Mix", function(alvo)
      iniciar(ctx, "mix", { "run", alvo }, raiz, alvo)
    end)
  else
    tarefas.avisar(ctx, "Abra um script .exs ou um arquivo de um projeto Mix.")
  end
end

return M
