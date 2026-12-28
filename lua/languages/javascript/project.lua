local M = {}

function M.contexto(arquivo)
  local extensao = (vim.fs.ext(arquivo) or ""):lower()
  local typescript = vim.tbl_contains({ "ts", "tsx", "mts", "cts" }, extensao)
  local raiz = vim.fs.root(arquivo, { "package.json", { "tsconfig.json", "jsconfig.json" } }) or vim.fs.dirname(arquivo)
  local manifesto = vim.fs.joinpath(raiz, "package.json")
  local pacote = {}
  local ok, linhas = pcall(vim.fn.readfile, manifesto)
  if ok then
    local valido, valor = pcall(vim.json.decode, table.concat(linhas, "\n"))
    if valido and type(valor) == "table" then
      pacote = valor
    end
  end
  return {
    nome = typescript and "TypeScript" or "JavaScript",
    raiz = raiz,
    typescript = typescript,
    jsx = extensao == "jsx" or extensao == "tsx",
    scripts = type(pacote.scripts) == "table" and pacote.scripts or {},
    entrada = pacote.main,
  }
end

function M.entrada(projeto, arquivo)
  local start = projeto.scripts.start
  local relativa = type(start) == "string" and start:match("^%s*node%s+([%w_./%-]+)%s*$") or projeto.entrada
  if type(relativa) == "string" then
    local alvo = vim.fs.normalize(vim.fs.joinpath(projeto.raiz, relativa))
    if vim.fs.relpath(projeto.raiz, alvo) and vim.fn.filereadable(alvo) == 1 then
      return alvo
    end
  end
  return arquivo
end

return M
