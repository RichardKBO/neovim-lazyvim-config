local tarefas = require("config.task_runner")
local M = {}

local function ambiente(ctx)
  for _, parte in ipairs(vim.split(ctx.pasta, "/", { plain = true })) do
    if parte == "SQLite" then
      return "SQLite"
    end
    if parte == "MySQL" then
      return "MySQL"
    end
  end
  if vim.bo[ctx.buffer].filetype == "mysql" or vim.endswith(ctx.arquivo:lower(), ".mysql") then
    return "MySQL"
  end
  local config = vim.fs.find(".sqllens.json", { path = ctx.pasta, upward = true })[1]
  if config then
    local ok, valores = pcall(function()
      return vim.json.decode(table.concat(vim.fn.readfile(config), "\n"))
    end)
    if ok and type(valores) == "table" then
      local raiz = vim.fs.dirname(config)
      if valores.default == "sqlite" then
        return "SQLite", raiz
      end
      if valores.default == "mysql" then
        return "MySQL", raiz
      end
    end
  end
end

function M.executar(arquivo)
  local ctx = tarefas.contexto(arquivo, "SQL")
  if not ctx then
    return
  end
  local dialeto, raiz = ambiente(ctx)
  raiz = raiz or ctx.pasta
  local function executar(escolha)
    if escolha == "MySQL" then
      local mysql = vim.fn.exepath("mysql")
      if mysql == "" then
        tarefas.avisar(ctx, "Cliente mysql indisponível.")
        return
      end
      tarefas.terminal(ctx, { "bash", "-c", 'exec "$1" -u root -p < "$2"', "nvim-sql", mysql, arquivo }, raiz, arquivo)
    elseif escolha == "SQLite" then
      local sqlite = vim.fn.exepath("sqlite3")
      if sqlite == "" then
        tarefas.avisar(ctx, "Cliente sqlite3 indisponível.")
        return
      end
      local conjunto, vistos = {}, {}
      for _, pasta in ipairs({ ctx.pasta, raiz }) do
        for nome, tipo in vim.fs.dir(pasta) do
          local caminho = vim.fs.joinpath(pasta, nome)
          if tipo == "file" and (nome:match("%.db$") or nome:match("%.sqlite3?$")) and not vistos[caminho] then
            conjunto[#conjunto + 1] = caminho
            vistos[caminho] = true
          end
        end
      end
      table.sort(conjunto)
      conjunto[#conjunto + 1] = ":memory:"
      tarefas.escolher(ctx, conjunto, "Banco SQLite (:memory: descarta os dados ao sair)", function(banco)
        tarefas.terminal(
          ctx,
          { "bash", "-c", 'exec "$1" -batch -bail "$2" < "$3"', "nvim-sql", sqlite, banco, arquivo },
          raiz,
          arquivo
        )
      end)
    end
  end
  if not tarefas.pronto(ctx, raiz) then
    return
  end
  if dialeto then
    executar(dialeto)
  else
    tarefas.escolher(ctx, { "SQLite", "MySQL" }, "Motor SQL", executar)
  end
end

return M
