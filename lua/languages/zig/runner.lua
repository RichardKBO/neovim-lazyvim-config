local tarefas = require("config.task_runner")
local M = {}
local assinatura = "\n[ \t]*pub%s+fn%s+main%s*%("

local function listar_steps(ctx, executar)
  tarefas.avisar(ctx, "Consultando os passos do build Zig…", vim.log.levels.INFO)
  vim.system(
    { "zig", "build", "--list-steps" },
    { cwd = ctx.raiz, text = true, timeout = 90000 },
    vim.schedule_wrap(function(resultado)
      if not tarefas.pronto(ctx, ctx.raiz) then
        return
      end
      if resultado.code ~= 0 then
        tarefas.avisar(
          ctx,
          vim.trim(resultado.stderr or "Falha ao consultar os passos do build."),
          vim.log.levels.ERROR
        )
        return
      end
      local steps = {}
      for linha in
        vim.gsplit(
          (resultado.stdout or "") .. "\n" .. (resultado.stderr or ""),
          "\n",
          { plain = true, trimempty = true }
        )
      do
        local nome = linha:match("^  ([%w_%-]+)")
        if nome and (nome == "run" or nome:match("^run[-_]")) then
          steps[#steps + 1] = nome
        end
      end
      if #steps == 0 then
        tarefas.avisar(
          ctx,
          "O build.zig não declara um passo run. Use Compilar no ZigMenu para gerar os executáveis."
        )
        return
      end
      tarefas.escolher(ctx, steps, "Passo de execução Zig", executar)
    end)
  )
end

function M.preparar(arquivo)
  local ctx = tarefas.contexto(arquivo, "Zig")
  if not ctx then
    return
  end
  local manifesto = vim.fs.find("build.zig", { path = ctx.pasta, upward = true })[1]
  ctx.raiz = manifesto and vim.fs.dirname(manifesto)
  if not tarefas.pronto(ctx, ctx.raiz) then
    return
  end
  if vim.fn.executable("zig") ~= 1 then
    tarefas.avisar(ctx, "Instale Zig ou coloque o compilador no PATH.")
    return
  end
  return ctx
end

function M.entrada(ctx, executar)
  local opcoes = {}
  if tarefas.tem_entrada(ctx.arquivo, assinatura) then
    opcoes = { ctx.arquivo }
  else
    local main = vim.fs.find("main.zig", { path = ctx.pasta, upward = true, stop = vim.uv.os_homedir() })[1]
    if main and tarefas.tem_entrada(main, assinatura) then
      opcoes = { main }
    end
  end
  tarefas.escolher(ctx, opcoes, "Executável Zig", executar)
end

function M.executar(arquivo, acao)
  local ctx = M.preparar(arquivo)
  if not ctx then
    return
  end
  if ctx.raiz then
    local function step(nome)
      tarefas.terminal(ctx, { "zig", "build", nome }, ctx.raiz, arquivo)
    end
    if acao == "testar" then
      step("test")
    elseif acao == "compilar" then
      tarefas.terminal(ctx, { "zig", "build" }, ctx.raiz, arquivo)
    else
      listar_steps(ctx, step)
    end
  elseif acao == "testar" then
    tarefas.terminal(ctx, { "zig", "test", arquivo, "-lc" }, ctx.pasta, arquivo)
  else
    M.entrada(ctx, function(alvo)
      local args = { "zig", acao == "compilar" and "build-exe" or "run", alvo, "-lc" }
      tarefas.terminal(ctx, args, vim.fs.dirname(alvo), alvo)
    end)
  end
end

return M
