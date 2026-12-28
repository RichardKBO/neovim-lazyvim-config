local tarefas = require("config.task_runner")
local runner = require("languages.zig.runner")
local M = {}

local function compilar(ctx, alvo)
  local raiz = ctx.raiz or vim.fs.dirname(alvo)
  if not tarefas.pronto(ctx, raiz, alvo) then
    return
  end
  local dap = require("dap")
  local adaptador = dap.adapters.codelldb
  if type(adaptador) ~= "table" or vim.fn.executable(adaptador.command) ~= 1 then
    tarefas.avisar(ctx, "CodeLLDB indisponível para depuração.")
    return
  end
  local destino = vim.fn.tempname()
  vim.fn.mkdir(destino, "p", 448)
  local pasta = ctx.raiz and vim.fs.joinpath(destino, "bin") or destino
  local comando = ctx.raiz and { "zig", "build", "--prefix", destino }
    or { "zig", "build-exe", alvo, "-lc", "-ODebug", "-femit-bin=" .. vim.fs.joinpath(destino, "app") }
  local function limpar()
    vim.fn.delete(destino, "rf")
  end
  tarefas.avisar(ctx, "Compilando para depuração…", vim.log.levels.INFO)
  vim.system(
    comando,
    { cwd = raiz, text = true, timeout = 60000 },
    vim.schedule_wrap(function(resultado)
      if resultado.code ~= 0 then
        limpar()
        tarefas.avisar(ctx, vim.trim(resultado.stderr or "Falha ao compilar."), vim.log.levels.ERROR)
        return
      end
      if not tarefas.pronto(ctx, raiz, alvo) or dap.session() then
        limpar()
        return
      end
      local aplicacoes = {}
      if vim.fn.isdirectory(pasta) == 1 then
        for nome, tipo in vim.fs.dir(pasta) do
          local caminho = vim.fs.joinpath(pasta, nome)
          if tipo == "file" and vim.fn.executable(caminho) == 1 then
            aplicacoes[#aplicacoes + 1] = caminho
          end
        end
      end
      if #aplicacoes == 0 then
        limpar()
        tarefas.avisar(ctx, "O build não instalou um executável nativo em bin/.")
        return
      end
      table.sort(aplicacoes)
      local function iniciar(programa)
        if not programa or not tarefas.pronto(ctx, raiz, alvo) or dap.session() then
          limpar()
          return
        end
        local function encerrar(sessao)
          if sessao.config.program ~= programa then
            return
          end
          dap.listeners.after.event_terminated[destino] = nil
          dap.listeners.after.disconnect[destino] = nil
          limpar()
        end
        dap.listeners.after.event_terminated[destino] = encerrar
        dap.listeners.after.disconnect[destino] = encerrar
        dap.run({
          type = "codelldb",
          request = "launch",
          name = "Zig",
          program = programa,
          cwd = raiz,
          disableASLR = false,
        })
      end
      if #aplicacoes == 1 then
        iniciar(aplicacoes[1])
      else
        vim.ui.select(aplicacoes, { prompt = "Executável para depurar", format_item = vim.fs.basename }, iniciar)
      end
    end)
  )
end

function M.depurar(arquivo)
  local ctx = runner.preparar(arquivo)
  if not ctx then
    return
  end
  if ctx.raiz then
    compilar(ctx, arquivo)
  else
    runner.entrada(ctx, function(alvo)
      compilar(ctx, alvo)
    end)
  end
end

return M
