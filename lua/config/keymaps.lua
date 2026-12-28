local tarefas_workspace = require("config.workspace_tasks")
tarefas_workspace.setup()

-- ========================================
-- F6 - EXECUTAR ARQUIVO ATUAL
-- ========================================

vim.keymap.set("n", "<F6>", function()
  local arquivo = vim.api.nvim_buf_get_name(0)

  if arquivo == "" then
    vim.notify("Nenhum arquivo aberto.", vim.log.levels.WARN)
    return
  end

  local tarefa = tarefas_workspace.identificar(arquivo)
  if tarefa then
    tarefas_workspace.executar(tarefa, arquivo)
    return
  end

  local extensao = vim.fn.fnamemodify(arquivo, ":e"):lower()

  -- C#
  if extensao == "cs" then
    require("languages.csharp.runner").executar(arquivo)

  -- Python
  elseif extensao == "py" then
    require("languages.python.runner").executar(arquivo)

  -- Java
  elseif extensao == "java" then
    require("languages.java.runner").executar(arquivo)

  -- Go
  elseif extensao == "go" then
    require("languages.go.runner").executar(arquivo)

  -- Rust
  elseif extensao == "rs" then
    require("languages.rust.runner").executar(arquivo)

  -- Kotlin
  elseif extensao == "kt" then
    require("languages.kotlin.runner").executar(arquivo)

  -- Ruby
  elseif extensao == "rb" then
    require("languages.ruby.runner").executar(arquivo)

  -- C / C++
  -- Detectar automaticamente a raiz CMake
  -- ou compilar um arquivo independente.
  elseif extensao == "c" or extensao == "cc" or extensao == "cpp" or extensao == "cxx" then
    require("languages.cpp.runner").executar(arquivo)

  -- PHP
  elseif extensao == "php" then
    require("languages.php.runner").executar(arquivo)

  -- Swift
  elseif extensao == "swift" then
    require("languages.swift.runner").executar(arquivo)

  else
    vim.notify("Extensao nao configurada: ." .. extensao, vim.log.levels.WARN)
  end
end, {
  desc = "Executar arquivo atual",
})

-- ========================================
-- F8 - DEBUGGER UNIVERSAL
-- ========================================

vim.keymap.set("n", "<F8>", function()
  local dap = require("dap")
  local filetype = vim.bo.filetype

  -- Continuar uma sessao existente.
  if dap.session() then
    dap.continue()
    return
  end

  local arquivo = vim.api.nvim_buf_get_name(0)
  local linguagem = tarefas_workspace.identificar(arquivo)
  if tarefas_workspace.depurar(linguagem, arquivo) then
    return
  end

  -- C/C++ possui F8 especifico no buffer.
  -- Quando indisponivel, o F8 global utiliza
  -- o mesmo debugger inteligente.
  if filetype == "cpp" or filetype == "c" then
    local arquivo = vim.api.nvim_buf_get_name(0)
    require("languages.cpp.debugger").depurar(arquivo)
    return
  end

  -- PHP - DEBUGGER CONTEXTUAL
  if filetype == "php" then
    local arquivo = vim.api.nvim_buf_get_name(0)
    require("languages.php.dap").depurar(arquivo)
    return
  end

  -- Demais linguagens.
  dap.continue()
end, {
  desc = "Iniciar ou continuar debugger",
})

local project_menus = {
  cm = { "CSharpMenu", "C#" },
  cp = { "CPPMenu", "C++" },
  gm = { "GoMenu", "Go" },
  jm = { "JavaMenu", "Java" },
  km = { "KotlinMenu", "Kotlin" },
  ph = { "PHPMenu", "PHP" },
  pm = { "PythonMenu", "Python" },
  rb = { "RubyMenu", "Ruby" },
  rm = { "RustMenu", "Rust" },
  sf = { "SwiftMenu", "Swift" },
}

for key, menu in pairs(project_menus) do
  vim.keymap.set("n", "<leader>" .. key, "<cmd>" .. menu[1] .. "<cr>", {
    desc = "Abrir menu " .. menu[2],
  })
end

-- ========================================
-- LAZYGIT - PROTECAO DE REPOSITORIO
-- ========================================

require("config.lazygit_safe").setup()
