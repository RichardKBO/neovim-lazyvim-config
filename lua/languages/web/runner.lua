local tarefas = require("config.task_runner")
local workspace = require("config.workspace")
local M = {}

local function referencia(pagina, css)
  local ok, linhas = pcall(vim.fn.readfile, pagina, "", 2000)
  if not ok then
    return false
  end
  for _, href in table.concat(linhas, "\n"):gmatch([[href%s*=%s*(["'])(.-)%1]]) do
    local caminho = vim.uri_decode(href:match("^[^#?]*"))
    if caminho ~= "" and not caminho:match("^%a[%w+.-]*:") and not vim.startswith(caminho, "/") then
      if vim.fs.normalize(vim.fs.joinpath(vim.fs.dirname(pagina), caminho)) == css then
        return true
      end
    end
  end
  return false
end

function M.executar(arquivo)
  local ctx = tarefas.contexto(arquivo, "Web")
  if not ctx or not tarefas.pronto(ctx) then
    return
  end
  local function abrir(pagina)
    if not tarefas.pronto(ctx, vim.fs.dirname(pagina), pagina) then
      return
    end
    local _, erro = vim.ui.open(vim.uri_from_fname(pagina))
    if erro then
      tarefas.avisar(ctx, erro, vim.log.levels.ERROR)
    end
  end
  if vim.bo[ctx.buffer].filetype == "html" or arquivo:lower():match("%.html?$") then
    abrir(arquivo)
    return
  end
  local css = workspace.projects("CSS") .. "/"
  local bases = {}
  local raiz =
    vim.fs.find({ "index.html", "index.htm" }, { path = ctx.pasta, upward = true, stop = vim.uv.os_homedir() })[1]
  bases[raiz and vim.fs.dirname(raiz) or ctx.pasta] = true
  if vim.startswith(arquivo, css) then
    local projeto = arquivo:sub(#css + 1):match("^([^/]+)/")
    if projeto then
      bases[vim.fs.joinpath(workspace.projects("HTML"), projeto)] = true
    end
  end
  local ligadas, paginas = {}, {}
  for base in pairs(bases) do
    if vim.fn.isdirectory(base) == 1 then
      for nome, tipo in vim.fs.dir(base, { depth = 2 }) do
        if tipo == "file" and nome:lower():match("%.html?$") then
          local pagina = vim.fs.joinpath(base, nome)
          if referencia(pagina, arquivo) then
            ligadas[pagina] = true
          end
          paginas[pagina] = true
        end
      end
    end
  end
  local escolhas = vim.tbl_keys(next(ligadas) and ligadas or paginas)
  table.sort(escolhas)
  if #escolhas == 0 then
    tarefas.avisar(ctx, "Nenhuma página HTML associada ao estilo foi encontrada.")
    return
  end
  tarefas.escolher(ctx, escolhas, "Página para pré-visualizar", abrir)
end

return M
