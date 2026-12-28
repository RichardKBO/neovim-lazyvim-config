local M = {}

local timeout_padrao = 2000

local function normalizar(caminho)
  return vim.fs.normalize(vim.uv.fs_realpath(caminho) or vim.fn.fnamemodify(caminho, ":p"))
end

-- String: arquivo/diretorio; numero: buffer; nil: buffer atual, depois cwd.
-- Capturar a origem sem mudar buffer, janela ou diretorio do editor.
local function resolver_referencia(referencia)
  local buffer
  if referencia == nil or referencia == "" then
    buffer = vim.api.nvim_get_current_buf()
  elseif type(referencia) == "number" then
    buffer = referencia == 0 and vim.api.nvim_get_current_buf() or referencia
    if not vim.api.nvim_buf_is_valid(buffer) then
      return nil, "Buffer Cargo invalido."
    end
  elseif type(referencia) ~= "string" then
    return nil, "Referencia Cargo deve ser caminho ou buffer."
  end

  local arquivo = buffer and vim.api.nvim_buf_get_name(buffer) or referencia
  local origem = buffer and "buffer" or "arquivo"
  local cwd = normalizar(vim.fn.getcwd())
  if arquivo == "" then
    origem = "cwd"
  else
    if not buffer then
      local encontrado = vim.fn.bufnr(arquivo)
      buffer = encontrado > 0 and encontrado or nil
    end
    arquivo = normalizar(arquivo)
  end
  local diretorio = arquivo == "" and cwd or arquivo
  if arquivo ~= "" then
    if vim.fn.isdirectory(arquivo) == 1 then
      origem = "diretorio"
    else
      diretorio = vim.fs.dirname(arquivo)
    end
  end
  return { arquivo = arquivo, buffer = buffer, cwd = cwd, origem = origem, diretorio = diretorio }
end

-- Mantem o primeiro retorno legado; acrescenta erro e snapshot da referencia.
function M.localizar_manifesto(referencia)
  local origem, erro = resolver_referencia(referencia)
  if not origem then
    return nil, erro
  end
  local manifesto = vim.fs.find("Cargo.toml", { upward = true, path = origem.diretorio })[1]
  if not manifesto then
    return nil, "Nenhum Cargo.toml encontrado.", origem
  end
  return normalizar(manifesto), nil, origem
end

local function dados_validos(dados)
  if type(dados) ~= "table" or type(dados.workspace_root) ~= "string" or dados.workspace_root == "" then
    return false
  end
  if
    type(dados.packages) ~= "table"
    or not vim.islist(dados.packages)
    or type(dados.workspace_members) ~= "table"
    or not vim.islist(dados.workspace_members)
  then
    return false
  end
  for _, pacote in ipairs(dados.packages) do
    if
      type(pacote) ~= "table"
      or type(pacote.id) ~= "string"
      or type(pacote.name) ~= "string"
      or type(pacote.manifest_path) ~= "string"
      or type(pacote.targets) ~= "table"
    then
      return false
    end
  end
  for _, id in ipairs(dados.workspace_members) do
    if type(id) ~= "string" then
      return false
    end
  end
  return true
end

-- Consulta local e limitada: nao resolver dependencias, atualizar lock ou instalar toolchain.
-- offline=false permite rede somente nesta consulta explicita, ainda com --locked.
-- Nao altera a politica dos comandos de build/check/test/clippy.
function M.metadata(manifesto, opcoes)
  opcoes = opcoes or {}
  if type(opcoes) ~= "table" then
    return nil, "Opcoes de consulta Cargo invalidas."
  end
  local limite = opcoes.timeout_ms == nil and timeout_padrao or opcoes.timeout_ms
  if type(limite) ~= "number" or limite < 1 or limite > 10000 or limite % 1 ~= 0 then
    return nil, "Timeout Cargo deve ser inteiro entre 1 e 10000 ms."
  end
  if opcoes.offline ~= nil and type(opcoes.offline) ~= "boolean" then
    return nil, "Opcao offline Cargo deve ser booleana."
  end
  local cargo = vim.fn.exepath("cargo")
  if cargo == "" then
    return nil, "Cargo nao encontrado no PATH."
  end
  if type(manifesto) ~= "string" or manifesto == "" or vim.fn.filereadable(manifesto) ~= 1 then
    return nil, "Cargo.toml nao encontrado."
  end
  manifesto = normalizar(manifesto)
  local argumentos =
    { cargo, "metadata", "--no-deps", "--format-version", "1", "--manifest-path", manifesto, "--locked" }
  if opcoes.offline ~= false then
    table.insert(argumentos, "--offline")
  end
  local info = { command = argumentos, timeout_ms = limite, offline = opcoes.offline ~= false }
  local ok, resultado = pcall(function()
    return vim
      .system(argumentos, {
        text = true,
        cwd = vim.fs.dirname(manifesto),
        timeout = limite,
        env = { RUSTUP_AUTO_INSTALL = "0" },
      })
      :wait()
  end)
  if not ok then
    info.tipo = "execucao"
    return nil, "Nao foi possivel consultar Cargo: " .. tostring(resultado), info
  end
  if type(resultado) ~= "table" or type(resultado.code) ~= "number" then
    info.tipo = "execucao"
    return nil, "Consulta Cargo terminou sem resultado de processo.", info
  end
  info.code, info.signal = resultado.code, resultado.signal
  if resultado.code == 124 then
    info.tipo = "timeout"
    return nil, "Consulta Cargo excedeu " .. limite .. " ms; nenhuma nova tentativa automatica.", info
  end
  if resultado.code ~= 0 then
    info.tipo = "cargo"
    local saida = vim.trim(resultado.stderr or "")
    if saida == "" then
      saida = vim.trim(resultado.stdout or "")
    end
    return nil, "Erro do Cargo (codigo " .. tostring(resultado.code) .. "):\n" .. saida:sub(1, 2000), info
  end
  local decodificou, dados = pcall(vim.json.decode, resultado.stdout or "")
  if not decodificou or not dados_validos(dados) then
    info.tipo = "metadados"
    return nil, "Nao foi possivel interpretar os metadados Cargo esperados.", info
  end
  return dados, nil, info
end

-- Campos legados preservados. Novos campos apenas descrevem contexto/inventario;
-- nao escolhem binario, nao compilam e nao calculam caminhos de executaveis.
function M.contexto(referencia, opcoes)
  local manifesto, erro, origem = M.localizar_manifesto(referencia)
  if not manifesto then
    return nil, erro
  end
  local dados, falha, consulta = M.metadata(manifesto, opcoes)
  if not dados then
    return nil, falha, consulta
  end
  local pacote_atual
  local por_id = {}
  for _, pacote in ipairs(dados.packages) do
    por_id[pacote.id] = pacote
    if normalizar(pacote.manifest_path) == manifesto then
      pacote_atual = pacote
    end
  end
  local raiz = normalizar(dados.workspace_root)
  local workspace_manifesto = vim.fs.joinpath(raiz, "Cargo.toml")
  if not pacote_atual and manifesto ~= workspace_manifesto then
    return nil, "Manifesto nao corresponde a package nem a raiz virtual do workspace.", consulta
  end
  local membros, membro_atual = {}, false
  for _, id in ipairs(dados.workspace_members) do
    if not por_id[id] then
      return nil, "Metadados Cargo sem package de um membro do workspace.", consulta
    end
    table.insert(membros, por_id[id])
    membro_atual = membro_atual or (pacote_atual ~= nil and id == pacote_atual.id)
  end
  table.sort(membros, function(a, b)
    return a.name < b.name
  end)
  return {
    manifesto = manifesto,
    diretorio = vim.fs.dirname(manifesto),
    pacote = pacote_atual,
    membro_workspace = membro_atual,
    workspace_root = raiz,
    workspace_manifesto = workspace_manifesto,
    dados = dados,
    referencia = origem,
    manifesto_virtual = pacote_atual == nil,
    pacotes_workspace = membros,
    targets = pacote_atual and pacote_atual.targets or {},
  },
    nil,
    consulta
end

return M
