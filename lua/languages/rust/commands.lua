local M = {}

local cargo_projeto = require("languages.rust.cargo")
local terminal = require("languages.rust.terminal")

local comandos = {
  check = "check",
  build = "build",
  test = "test",
  clippy = "clippy",
  fmt_check = "fmt",
}

-- Composicao independente da abertura do terminal, tambem utilizavel em testes.
function M.argumentos(acao, contexto, cargo)
  if not comandos[acao] then
    return nil, "Comando Cargo desconhecido: " .. tostring(acao)
  end
  if type(cargo) ~= "string" or cargo == "" then
    return nil, "Cargo nao encontrado no PATH."
  end
  if type(contexto) ~= "table" or type(contexto.manifesto) ~= "string" then
    return nil, "Contexto Cargo invalido."
  end
  local argumentos = { cargo, comandos[acao], "--manifest-path", contexto.manifesto }
  if acao == "fmt_check" then
    -- -p limita ao pacote ativo ou aos membros explicitos da raiz virtual.
    -- --all tambem percorre dependencias path externas: nao equivale a --workspace.
    local pacotes = contexto.pacote and { contexto.pacote } or contexto.pacotes_workspace or {}
    if #pacotes == 0 then
      return nil, "Workspace Cargo sem packages para verificar formatacao."
    end
    for _, pacote in ipairs(pacotes) do
      if type(pacote.name) ~= "string" or pacote.name == "" then
        return nil, "Package Cargo sem nome para verificar formatacao."
      end
      table.insert(argumentos, "--package")
      table.insert(argumentos, pacote.name)
    end
    table.insert(argumentos, "--")
    table.insert(argumentos, "--check")
  elseif not contexto.pacote then
    -- Sem alteracao dos comandos existentes: raiz virtual opera sobre os membros.
    table.insert(argumentos, "--workspace")
  end
  return argumentos
end

function M.executar(acao, referencia)
  if not comandos[acao] then
    return nil, "Comando Cargo desconhecido: " .. tostring(acao)
  end
  if referencia ~= nil and type(referencia) ~= "string" and type(referencia) ~= "number" then
    return nil, "Referencia Cargo deve ser caminho ou buffer."
  end
  local buffer = type(referencia) == "number" and referencia
    or (referencia and vim.fn.bufnr(referencia) or vim.api.nvim_get_current_buf())
  if buffer == 0 then
    buffer = vim.api.nvim_get_current_buf()
  end
  -- Recusar o arquivo atual alterado antes de iniciar a consulta de metadados.
  if
    buffer > 0
    and vim.api.nvim_buf_is_valid(buffer)
    and vim.api.nvim_buf_is_loaded(buffer)
    and vim.bo[buffer].modified
  then
    return nil, "Salve o arquivo com :w antes de executar Cargo."
  end
  local contexto, erro = cargo_projeto.contexto(referencia)
  if not contexto then
    return nil, erro
  end
  local argumentos, falha = M.argumentos(acao, contexto, vim.fn.exepath("cargo"))
  if not argumentos then
    return nil, falha
  end
  return terminal.executar(argumentos, contexto.diretorio)
end

return M
