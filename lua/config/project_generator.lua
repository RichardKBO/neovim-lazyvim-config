local M = {}
local workspace = require("config.workspace")

local native = {
  cpp = {
    { label = "Projeto C++ com Meson", run = function() require("languages.cpp.projects").criar("meson", workspace.projects("C++")) end },
    { label = "Projeto C++ com CMake", run = function() require("languages.cpp.projects").criar("cmake", workspace.projects("C++")) end },
  },
  java = {
    { label = "Projeto Java com Maven", run = function() require("languages.java.projects").criar_maven(workspace.projects("Java")) end },
    { label = "Projeto Java com Gradle", run = function() require("languages.java.gradle_projects").criar(workspace.projects("Java")) end },
  },
  csharp = {
    { label = "Console ou biblioteca com dotnet", run = function() require("languages.csharp.menu").criar_projeto(workspace.projects("CSharp")) end },
  },
  go = {
    { label = "Projeto com go mod init", run = function() require("languages.go.projects").criar(workspace.projects("Go")) end },
  },
  kotlin = {
    { label = "Projeto Kotlin/JVM com Gradle", run = function() require("languages.kotlin.projects").criar() end },
  },
  ruby = {
    { label = "Projeto Ruby simples ou com Bundler", run = function() require("languages.ruby.projects").criar(workspace.projects("Ruby")) end },
  },
  rust = {
    { label = "Projeto com cargo new", run = function() require("languages.rust.menu").criar_projeto_independente(workspace.projects("Rust")) end },
  },
  swift = {
    { label = "Executável com swift package init", run = function() require("languages.swift.menu").criar_projeto() end },
  },
  typescript = {
    { label = "Projeto ESM com npm e TSX", run = function() require("languages.typescript.menu").criar_projeto() end },
  },
}

local function label(item)
  return item.label
end

local function notify(message, level)
  vim.notify(message, level or vim.log.levels.INFO, { title = "Novo projeto" })
end

local function generate(directory, language, model, name, window)
  local python = vim.fn.exepath("python3")
  if python == "" then
    notify("Python 3 é necessário para criar projetos a partir de modelos.", vim.log.levels.ERROR)
    return
  end

  local command = {
    python, "-I", "-B", vim.fs.joinpath(directory, "generate.py"),
    workspace.root(), language.id, model.dir, name,
  }
  vim.system(command, { text = true, timeout = language.id == "zig" and 120000 or 60000, env = { DOTNET_CLI_TELEMETRY_OPTOUT = "1" } },
    vim.schedule_wrap(function(result)
      if result.code ~= 0 then
        local error = vim.trim(result.stderr or "")
        notify(error ~= "" and error or "A criação do projeto falhou.", vim.log.levels.ERROR)
        return
      end
      local ok, project = pcall(vim.json.decode, result.stdout)
      if not ok or type(project) ~= "table" or not project.root or not project.entry then
        notify("Confira a pasta de projetos. O gerador retornou uma resposta inválida.", vim.log.levels.ERROR)
        return
      end
      notify("Projeto criado em " .. project.root)
      if vim.api.nvim_win_is_valid(window) and vim.api.nvim_get_current_win() == window then
        vim.cmd.tabedit(vim.fn.fnameescape(project.entry))
        vim.cmd.tcd(vim.fn.fnameescape(project.root))
      end
    end)
  )
end

local function confirm(directory, language, model, window)
  if model.run then
    model.run()
    return
  end
  if model.dotnet and vim.fn.executable("dotnet") ~= 1 then
    notify("O SDK .NET é necessário para este modelo.", vim.log.levels.WARN)
    return
  end

  vim.ui.input({ prompt = "Nome do projeto" }, function(name)
    if not name or vim.trim(name) == "" then
      return
    end
    name = vim.trim(name)
    if #name > 80 or not name:match("^[A-Za-z][A-Za-z0-9_-]*$") or name:lower() == "node_modules" then
      notify("Comece com uma letra e use até 80 letras, números, hífens ou sublinhados.", vim.log.levels.WARN)
      return
    end
    local destination = vim.fs.joinpath(workspace.projects(language.label), name)
    if vim.uv.fs_lstat(destination) then
      notify("Já existe um projeto em " .. destination, vim.log.levels.WARN)
      return
    end
    vim.ui.select({ "Criar o projeto", "Cancelar" }, {
      prompt = destination .. (model.framework and (" · " .. model.framework) or ""),
    }, function(selected)
      if selected == "Criar o projeto" then
        generate(directory, language, model, name, window)
      end
    end)
  end)
end

function M.open(language_id)
  local directory = vim.fs.joinpath(vim.fn.stdpath("config"), "tools", "project-generator")
  local ok, languages = pcall(function()
    return vim.json.decode(table.concat(vim.fn.readfile(vim.fs.joinpath(directory, "catalogo.json")), "\n"))
  end)
  if not ok then
    notify("Não foi possível ler o catálogo local de modelos.", vim.log.levels.ERROR)
    return
  end
  vim.list_extend(languages, {
    { id = "java", label = "Java", models = {} },
  })
  table.sort(languages, function(a, b) return a.label:lower() < b.label:lower() end)
  local window = vim.api.nvim_get_current_win()
  local function choose_models(language)
    if not language then
      return
    end
    local models = vim.list_extend(vim.deepcopy(native[language.id] or {}), language.models)
    vim.ui.select(models, { prompt = "Tipo de projeto " .. language.label, format_item = label }, function(model)
      if model and vim.api.nvim_win_is_valid(window) and vim.api.nvim_get_current_win() == window then
        confirm(directory, language, model, window)
      end
    end)
  end
  if language_id then
    for _, language in ipairs(languages) do
      if language.id == language_id then
        choose_models(language)
        return
      end
    end
    notify("Linguagem sem modelos disponíveis.", vim.log.levels.WARN)
    return
  end
  vim.ui.select(languages, { prompt = "Linguagem do projeto", format_item = label }, choose_models)
end

function M.menu_item(language)
  return {
    nome = "Modelos de projeto",
    executar = function() M.open(language) end,
  }
end

function M.setup()
  vim.api.nvim_create_user_command("NovoProjeto", function(opts)
    M.open(opts.args ~= "" and opts.args or nil)
  end, { nargs = "?", desc = "Criar projeto por linguagem e modelo" })
  vim.keymap.set("n", "<leader>pn", M.open, { desc = "Novo projeto" })
end

return M
