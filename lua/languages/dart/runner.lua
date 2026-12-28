local tarefas = require("config.task_runner")
local sdk = require("languages.dart.sdk")
local M = {}
local assinatura = "\n[ \t]*[%w_<>? \t]*main[ \t]*%("

local function executavel(path)
  return tarefas.tem_entrada(path, assinatura)
end

local function entradas(raiz, flutter)
  if flutter then
    local main = vim.fs.joinpath(raiz, "lib", "main.dart")
    return executavel(main) and { main } or {}
  end
  local opcoes = {}
  for _, pasta in ipairs({ "bin", "example", "tool" }) do
    local diretorio = vim.fs.joinpath(raiz, pasta)
    if vim.fn.isdirectory(diretorio) == 1 then
      for nome, tipo in vim.fs.dir(diretorio, { depth = 2 }) do
        local caminho = vim.fs.joinpath(diretorio, nome)
        if tipo == "file" and vim.endswith(nome, ".dart") and executavel(caminho) then
          opcoes[#opcoes + 1] = caminho
        end
      end
    end
  end
  table.sort(opcoes)
  return opcoes
end

function M.preparar(arquivo, testar, aceitar)
  local ctx = tarefas.contexto(arquivo, "Dart")
  if not ctx then
    return
  end
  local manifesto = vim.fs.find("pubspec.yaml", { path = ctx.pasta, upward = true })[1]
  local raiz = manifesto and vim.fs.dirname(manifesto) or ctx.pasta
  local flutter = manifesto and tarefas.tem_entrada(manifesto, "\n[ \t]+sdk:[ \t]*flutter")
  local comando = flutter and "flutter" or sdk()
  if not tarefas.pronto(ctx, raiz) then
    return
  end
  local pacotes = manifesto and vim.fs.joinpath(raiz, ".dart_tool", "package_config.json")
  local precisa_pacotes = flutter
    or testar
    or vim.endswith(arquivo, "_test.dart")
    or (manifesto and tarefas.tem_entrada(manifesto, "\ndependencies:"))
  if pacotes and precisa_pacotes and vim.fn.filereadable(pacotes) ~= 1 then
    tarefas.avisar(
      ctx,
      "Prepare as dependências do projeto com " .. (flutter and "flutter pub get." or "dart pub get.")
    )
    return
  end
  if testar or vim.endswith(arquivo, "_test.dart") then
    if not manifesto then
      tarefas.avisar(ctx, "Abra um projeto com pubspec.yaml para executar testes.")
      return
    end
    local args = flutter and { comando, "test", "--no-pub" } or { comando, "test" }
    if vim.endswith(arquivo, "_test.dart") then
      args[#args + 1] = arquivo
    end
    aceitar(ctx, args, raiz, arquivo, flutter, true)
    return
  end
  local opcoes = executavel(arquivo) and { arquivo } or (manifesto and entradas(raiz, flutter) or {})
  tarefas.escolher(ctx, opcoes, "Executável Dart", function(alvo)
    local args = flutter and { comando, "run", "--no-pub", "--target", alvo } or { comando, alvo }
    aceitar(ctx, args, raiz, alvo, flutter, false)
  end)
end

function M.executar(arquivo, testar)
  M.preparar(arquivo, testar, function(ctx, args, raiz, alvo)
    tarefas.terminal(ctx, args, raiz, alvo)
  end)
end

return M
