local M = {}
local api = vim.api
local slots = {}

function M.avisar(ctx, mensagem, nivel)
  vim.notify(mensagem, nivel or vim.log.levels.WARN, { title = ctx.nome })
end

function M.contexto(arquivo, nome)
  local buffer = api.nvim_get_current_buf()
  if not arquivo or arquivo == "" or vim.fn.filereadable(arquivo) ~= 1 or api.nvim_buf_get_name(buffer) ~= arquivo then
    M.avisar({ nome = nome }, "Abra um arquivo salvo para executar.")
    return
  end
  return {
    arquivo = arquivo,
    pasta = vim.fs.dirname(arquivo),
    buffer = buffer,
    janela = api.nvim_get_current_win(),
    aba = api.nvim_get_current_tabpage(),
    nome = nome,
  }
end

function M.pronto(ctx, raiz, alvo)
  if
    not api.nvim_win_is_valid(ctx.janela)
    or api.nvim_win_get_buf(ctx.janela) ~= ctx.buffer
    or api.nvim_get_current_win() ~= ctx.janela
    or api.nvim_buf_get_name(ctx.buffer) ~= ctx.arquivo
  then
    return false
  end
  for _, buffer in ipairs(api.nvim_list_bufs()) do
    local nome = api.nvim_buf_get_name(buffer)
    if
      vim.bo[buffer].modified and (buffer == ctx.buffer or nome == alvo or (raiz and vim.startswith(nome, raiz .. "/")))
    then
      M.avisar(ctx, "Salve " .. vim.fs.basename(nome) .. " antes de continuar.")
      return false
    end
  end
  if alvo and vim.fn.filereadable(alvo) ~= 1 then
    M.avisar(ctx, "Arquivo indisponível " .. alvo)
    return false
  end
  return true
end

function M.escolher(ctx, opcoes, prompt, aceitar)
  if not M.pronto(ctx) then
    return
  end
  if #opcoes == 0 then
    M.avisar(ctx, "Nenhum ponto de entrada encontrado.")
  elseif #opcoes == 1 then
    aceitar(opcoes[1])
  else
    vim.ui.select(opcoes, { prompt = prompt }, function(opcao)
      if opcao and M.pronto(ctx) then
        aceitar(opcao)
      end
    end)
  end
end

function M.tem_entrada(caminho, padrao)
  if vim.fn.filereadable(caminho) ~= 1 then
    return false
  end
  local ok, linhas = pcall(vim.fn.readfile, caminho)
  return ok and ("\n" .. table.concat(linhas, "\n")):match(padrao) ~= nil
end

function M.terminal(ctx, comando, raiz, alvo, env)
  if not M.pronto(ctx, raiz, alvo) then
    return
  end
  if vim.fn.executable(comando[1]) ~= 1 then
    M.avisar(ctx, "Executável indisponível " .. comando[1], vim.log.levels.ERROR)
    return
  end
  local por_aba = slots[ctx.aba] or {}
  slots[ctx.aba] = por_aba
  local anterior = por_aba[ctx.nome]
  local janela
  if
    anterior
    and api.nvim_win_is_valid(anterior.janela)
    and api.nvim_win_get_tabpage(anterior.janela) == ctx.aba
    and api.nvim_win_get_buf(anterior.janela) == anterior.buffer
  then
    janela = anterior.janela
  end
  if anterior and anterior.job and vim.fn.jobwait({ anterior.job }, 0)[1] == -1 then
    if janela then
      api.nvim_set_current_win(janela)
    end
    M.avisar(ctx, "Já existe uma execução ativa nesta aba.")
    return
  end
  local buffer = api.nvim_create_buf(false, true)
  vim.bo[buffer].bufhidden = "wipe"
  vim.bo[buffer].swapfile = false
  if not janela then
    vim.cmd("botright 12split")
    janela = api.nvim_get_current_win()
  end
  api.nvim_win_set_buf(janela, buffer)
  api.nvim_set_current_win(janela)
  local atual = { janela = janela, buffer = buffer }
  por_aba[ctx.nome] = atual
  local saiu = false
  local ok, job = pcall(vim.fn.jobstart, comando, {
    term = true,
    cwd = raiz or ctx.pasta,
    env = env,
    on_exit = function(_, status)
      saiu = true
      atual.job = nil
      if status ~= 0 and api.nvim_buf_is_valid(buffer) then
        M.avisar(ctx, "A execução terminou com código " .. status .. ". Confira a saída no terminal.")
      end
    end,
  })
  if not ok or job <= 0 then
    por_aba[ctx.nome] = nil
    if api.nvim_win_is_valid(janela) and api.nvim_win_get_buf(janela) == buffer then
      api.nvim_win_close(janela, true)
    end
    M.avisar(ctx, "Não foi possível iniciar o terminal.", vim.log.levels.ERROR)
    return
  end
  if not saiu then
    atual.job = job
  end
  if
    not api.nvim_win_is_valid(janela)
    or api.nvim_win_get_tabpage(janela) ~= ctx.aba
    or api.nvim_win_get_buf(janela) ~= buffer
  then
    -- O job retornado pertence ao buffer criado nesta chamada.
    if not saiu then
      pcall(vim.fn.jobstop, job)
    end
    return
  end
  if api.nvim_get_current_win() == janela then
    vim.cmd.startinsert()
  end
end

api.nvim_create_autocmd("TabClosed", {
  group = api.nvim_create_augroup("WorkspaceTaskTerminals", { clear = true }),
  callback = function()
    for aba in pairs(slots) do
      if not api.nvim_tabpage_is_valid(aba) then
        slots[aba] = nil
      end
    end
  end,
})

return M
