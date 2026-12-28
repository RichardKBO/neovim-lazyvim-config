local M = {}

local grupos = {
  javascript = {
    titulo = "JavaScript",
    comando = "JavaScriptMenu",
    tecla = "js",
    extensoes = { js = true, mjs = true, cjs = true, jsx = true },
    testar = "testar",
    dap = "typescript",
  },
  typescript = {
    titulo = "TypeScript",
    comando = "TypeScriptMenu",
    tecla = "tm",
    extensoes = { ts = true, tsx = true, mts = true, cts = true },
    testar = "testar",
    dap = "typescript",
  },
  lua = { titulo = "Lua", comando = "LuaMenu", tecla = "pl", extensoes = { lua = true }, gerar = false },
  dart = {
    titulo = "Dart",
    comando = "DartMenu",
    tecla = "dm",
    extensoes = { dart = true },
    nomes = { ["pubspec.yaml"] = true },
    testar = true,
    dap = "dart",
  },
  elixir = {
    titulo = "Elixir",
    comando = "ElixirMenu",
    tecla = "xm",
    extensoes = { ex = true, exs = true, heex = true, eex = true },
    testar = true,
  },
  zig = {
    titulo = "Zig",
    comando = "ZigMenu",
    tecla = "zm",
    extensoes = { zig = true, zon = true },
    testar = "testar",
    compilar = true,
    dap = "zig",
  },
  sql = { titulo = "SQL", comando = "SQLMenu", tecla = "pq", extensoes = { sql = true, mysql = true } },
  html = {
    titulo = "HTML",
    modulo = "web",
    comando = "HTMLMenu",
    tecla = "hm",
    extensoes = { html = true, htm = true, xhtml = true },
    acao = "Pré-visualizar no navegador",
  },
  css = {
    titulo = "CSS",
    modulo = "web",
    comando = "CSSMenu",
    tecla = "hc",
    extensoes = { css = true, scss = true, less = true },
    acao = "Pré-visualizar a página associada",
  },
}

function M.identificar(arquivo)
  local extensao = vim.fn.fnamemodify(arquivo, ":e"):lower()
  local nome = vim.fs.basename(arquivo)
  for id, grupo in pairs(grupos) do
    if grupo.extensoes[extensao] or (grupo.nomes and grupo.nomes[nome]) then
      return id
    end
  end
end

function M.executar(id, arquivo, acao)
  local grupo = grupos[id]
  require("languages." .. (grupo.modulo or id) .. ".runner").executar(arquivo, acao)
end

function M.depurar(id, arquivo)
  local grupo = grupos[id]
  if grupo and grupo.dap then
    require("languages." .. grupo.dap .. ".dap").depurar(arquivo)
    return true
  end
end

function M.menu(id)
  local grupo = grupos[id]
  local janela = vim.api.nvim_get_current_win()
  local buffer = vim.api.nvim_get_current_buf()
  local arquivo = vim.api.nvim_buf_get_name(buffer)
  local opcoes = {}
  if grupo.gerar ~= false then
    opcoes[#opcoes + 1] = {
      nome = "Criar projeto",
      executar = function()
        require("config.project_generator").open(id)
      end,
    }
  end
  if id == "typescript" then
    opcoes[#opcoes + 1] = {
      nome = "Criar novo projeto TypeScript",
      executar = require("languages.typescript.menu").criar_projeto,
    }
  end
  if M.identificar(arquivo) == id or grupo.gerar == false then
    opcoes[#opcoes + 1] = {
      nome = grupo.acao or "Executar",
      executar = function()
        if M.identificar(arquivo) == id then
          M.executar(id, arquivo)
        else
          vim.notify("Abra um arquivo " .. grupo.titulo .. " salvo para executar.", vim.log.levels.WARN)
        end
      end,
    }
    if grupo.testar then
      opcoes[#opcoes + 1] = {
        nome = "Executar testes",
        executar = function()
          M.executar(id, arquivo, grupo.testar)
        end,
      }
    end
    if grupo.dap then
      opcoes[#opcoes + 1] = {
        nome = "Depurar",
        executar = function()
          M.depurar(id, arquivo)
        end,
      }
    end
    if grupo.compilar then
      opcoes[#opcoes + 1] = {
        nome = "Compilar",
        executar = function()
          M.executar(id, arquivo, "compilar")
        end,
      }
    end
  end
  vim.ui.select(opcoes, {
    prompt = grupo.titulo,
    format_item = function(item)
      return item.nome
    end,
  }, function(item)
    if item and vim.api.nvim_get_current_win() == janela and vim.api.nvim_get_current_buf() == buffer then
      item.executar()
    end
  end)
end

function M.ajuda(arquivo)
  local id = M.identificar(arquivo)
  if not id then
    return
  end
  local grupo = grupos[id]
  local teclas = grupo.tecla:sub(1, 1) .. " " .. grupo.tecla:sub(2)
  local linhas = {
    "[" .. grupo.titulo:upper() .. "]",
    "  F6            " .. (grupo.acao or "Executar no contexto do projeto"),
    "  F7            Abrir menu " .. grupo.titulo,
    "  Espaco + " .. teclas .. "   :" .. grupo.comando,
    "",
  }
  if grupo.dap then
    table.insert(linhas, 3, "  F5 / F8       Breakpoint / iniciar ou continuar depuração")
  end
  return linhas
end

local function configurar_buffer(buffer)
  if vim.bo[buffer].buftype ~= "" then
    return
  end
  local id = M.identificar(vim.api.nvim_buf_get_name(buffer))
  if id then
    vim.keymap.set("n", "<F7>", function()
      M.menu(id)
    end, { buffer = buffer, desc = "Abrir menu " .. grupos[id].titulo })
  end
end

function M.setup()
  for id, grupo in pairs(grupos) do
    vim.api.nvim_create_user_command(grupo.comando, function()
      M.menu(id)
    end, { desc = "Abrir menu " .. grupo.titulo })
    vim.keymap.set("n", "<leader>" .. grupo.tecla, function()
      M.menu(id)
    end, { desc = "Abrir menu " .. grupo.titulo })
  end
  vim.api.nvim_create_autocmd("FileType", {
    group = vim.api.nvim_create_augroup("WorkspaceTaskKeys", { clear = true }),
    callback = function(ev)
      configurar_buffer(ev.buf)
    end,
  })
  for _, buffer in ipairs(vim.api.nvim_list_bufs()) do
    if vim.api.nvim_buf_is_loaded(buffer) then
      configurar_buffer(buffer)
    end
  end
end

return M
