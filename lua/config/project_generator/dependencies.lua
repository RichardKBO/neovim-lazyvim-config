local M = {}

local function notify(message, level)
  vim.notify(message, level or vim.log.levels.INFO, { title = "Novo projeto" })
end

local function selected_ids(items)
  local ids = {}
  for _, item in ipairs(items) do
    table.insert(ids, item.id)
  end
  return table.concat(ids, ",")
end

local function apply(directory, language, model, project, items)
  local manager = items[1].manager
  local names = {}
  for _, item in ipairs(items) do
    table.insert(names, item.name)
  end
  vim.ui.select({ "Confirmar e adicionar", "Cancelar" }, {
    prompt = "Executará " .. manager .. " para adicionar: " .. table.concat(names, ", "),
  }, function(choice)
    if choice ~= "Confirmar e adicionar" then
      return
    end
    local python = vim.fn.exepath("python3")
    if python == "" then
      notify("Python 3 é necessário para adicionar dependências.", vim.log.levels.ERROR)
      return
    end
    local command = {
      python, "-I", "-B", vim.fs.joinpath(directory, "dependencies.py"),
      "add", project, language.id, model.dir, selected_ids(items), "--confirm",
    }
    vim.system(command, { text = true, timeout = 300000 }, vim.schedule_wrap(function(result)
      if result.code ~= 0 then
        local error = vim.trim(result.stderr or "")
        notify(error ~= "" and error or "Falha ao adicionar dependências.", vim.log.levels.ERROR)
        return
      end
      notify("Dependências adicionadas em " .. project)
    end))
  end)
end

local function select_items(directory, language, model, project, items)
  if #items == 0 then
    return
  end
  local by_id = {}
  for _, item in ipairs(items) do
    by_id[item.id] = item
  end
  local chosen = {}
  local function choose_next()
    local options = {}
    for _, item in ipairs(items) do
      if not chosen[item.id] then
        table.insert(options, item)
      end
    end
    table.insert(options, { done = true, name = "Concluir seleção" })
    vim.ui.select(options, {
      prompt = "Dependências opcionais · " .. language.label,
      format_item = function(item)
        if item.done then
          return item.name
        end
        return item.name .. " · " .. item.group
      end,
    }, function(item)
      if not item then
        return
      end
      if item.done then
        local selected = {}
        for id in pairs(chosen) do
          table.insert(selected, by_id[id])
        end
        table.sort(selected, function(a, b)
          return a.id < b.id
        end)
        if #selected > 0 then
          apply(directory, language, model, project, selected)
        end
        return
      end
      chosen[item.id] = true
      choose_next()
    end)
  end
  choose_next()
end

function M.select(directory, language, model, project)
  local catalog = vim.fs.joinpath(directory, "languages", language.id, "dependencias.json")
  if vim.fn.filereadable(catalog) ~= 1 then
    return
  end
  local python = vim.fn.exepath("python3")
  if python == "" then
    notify("Python 3 é necessário para consultar as dependências opcionais.", vim.log.levels.ERROR)
    return
  end
  vim.system({
    python, "-I", "-B", vim.fs.joinpath(directory, "dependencies.py"),
    "list", project, language.id, model.dir,
  }, { text = true, timeout = 30000 }, vim.schedule_wrap(function(result)
    if result.code ~= 0 then
      local error = vim.trim(result.stderr or "")
      notify(error ~= "" and error or "Falha ao consultar dependências disponíveis.", vim.log.levels.ERROR)
      return
    end
    local ok, items = pcall(vim.json.decode, result.stdout or "")
    if not ok or type(items) ~= "table" then
      notify("O seletor de dependências recebeu uma resposta inválida.", vim.log.levels.ERROR)
      return
    end
    select_items(directory, language, model, project, items)
  end))
end

return M
