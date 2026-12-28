-- Testes unitarios sem plugins, rede ou Cargo real.
-- R03_REPO: worktree; R03_RESULT: arquivo JSON de evidencia; R03_FIXTURES: fixtures isoladas.
local repo = assert(vim.env.R03_REPO)
vim.opt.rtp:prepend(repo)
package.path = repo .. "/lua/?.lua;" .. repo .. "/lua/?/init.lua;" .. package.path
local cargo = require("languages.rust.cargo")
local commands = require("languages.rust.commands")
local terminal = require("languages.rust.terminal")
assert(debug.getinfo(commands.argumentos, "S").source == "@" .. repo .. "/lua/languages/rust/commands.lua")
local results = {}
local cleanup = function() end
local function test(name, fn)
  local ok, err = pcall(fn)
  cleanup()
  results[#results + 1] =
    { name = name, status = ok and "APROVADO" or "FALHOU", error = not ok and tostring(err) or nil }
end
local function eq(a, b)
  assert(vim.deep_equal(a, b), vim.inspect({ expected = b, actual = a }))
end
local real_system, real_exepath, real_terminal = vim.system, vim.fn.exepath, terminal.executar
local manifest = vim.env.R03_FIXTURES .. "/A biblioteca/Cargo.toml"
local function metadata_result(result, callback)
  local count = 0
  vim.system = function(argv, opts)
    count = count + 1
    if callback then
      callback(argv, opts)
    end
    return {
      wait = function()
        return result
      end,
    }
  end
  return function()
    return count
  end
end
local function reset()
  vim.system, vim.fn.exepath = real_system, real_exepath
  terminal.executar = real_terminal
end
cleanup = reset
local fixture = {
  workspace_root = vim.fs.dirname(manifest),
  workspace_members = { "package-a" },
  packages = { { id = "package-a", name = "a", manifest_path = manifest, targets = {} } },
}
test("metadata_local_locked_bounded", function()
  local count = metadata_result({ code = 0, stdout = vim.json.encode(fixture) }, function(argv, opts)
    assert(vim.tbl_contains(argv, "--locked") and vim.tbl_contains(argv, "--offline"))
    assert(vim.tbl_contains(argv, "--no-deps"))
    eq(opts.timeout, 2000)
    eq(opts.cwd, vim.fs.dirname(manifest))
    eq(opts.env, { RUSTUP_AUTO_INSTALL = "0" })
  end)
  local data, err, info = cargo.metadata(manifest)
  eq(data, fixture)
  eq(err, nil)
  eq(info.code, 0)
  eq(count(), 1)
  reset()
end)
test("metadata_explicit_online_does_not_change_global_environment", function()
  local old = vim.env.CARGO_NET_OFFLINE
  metadata_result({ code = 0, stdout = vim.json.encode(fixture) }, function(argv, opts)
    assert(not vim.tbl_contains(argv, "--offline"))
    assert(vim.tbl_contains(argv, "--locked"))
    eq(opts.timeout, 70)
  end)
  assert(cargo.metadata(manifest, { offline = false, timeout_ms = 70 }))
  eq(vim.env.CARGO_NET_OFFLINE, old)
  reset()
end)
for _, entry in ipairs({
  { name = "timeout_no_retry", result = { code = 124, signal = 9 }, kind = "timeout" },
  { name = "missing_process_result", kind = "execucao" },
  { name = "cargo_failure_stderr", result = { code = 101, stdout = "", stderr = "invalid manifest" }, kind = "cargo" },
  { name = "invalid_json", result = { code = 0, stdout = "not-json" }, kind = "metadados" },
  { name = "invalid_shape", result = { code = 0, stdout = "{}" }, kind = "metadados" },
}) do
  test(entry.name, function()
    local count = metadata_result(entry.result)
    local data, err, info = cargo.metadata(manifest)
    eq(data, nil)
    assert(type(err) == "string" and err ~= "")
    eq(info.tipo, entry.kind)
    eq(count(), 1)
    reset()
  end)
end
test("spawn_failure_returned", function()
  vim.system = function()
    error("synthetic spawn failure")
  end
  local data, err, info = cargo.metadata(manifest)
  eq(data, nil)
  assert(err:find("synthetic spawn failure", 1, true))
  eq(info.tipo, "execucao")
  reset()
end)
test("context_missing_workspace_member_returned", function()
  local data = vim.deepcopy(fixture)
  data.workspace_members = { "unknown-package" }
  metadata_result({ code = 0, stdout = vim.json.encode(data) })
  local ctx, err = cargo.contexto(manifest)
  eq(ctx, nil)
  assert(err:find("membro", 1, true))
end)
test("context_never_selects_unrelated_package", function()
  local data = vim.deepcopy(fixture)
  data.workspace_root = vim.fs.dirname(manifest) .. "/other"
  data.packages[1].manifest_path = data.workspace_root .. "/Cargo.toml"
  metadata_result({ code = 0, stdout = vim.json.encode(data) })
  local ctx, err = cargo.contexto(manifest)
  eq(ctx, nil)
  assert(err:find("nao corresponde", 1, true))
end)
test("invalid_options_do_not_spawn", function()
  local count = metadata_result({})
  for _, opts in ipairs({ { timeout_ms = 0 }, { timeout_ms = false }, { timeout_ms = 10001 }, { offline = "yes" } }) do
    local data, err = cargo.metadata(manifest, opts)
    eq(data, nil)
    assert(err)
  end
  eq(count(), 0)
  reset()
end)
test("missing_manifest_does_not_spawn", function()
  local count = metadata_result({})
  local d, e = cargo.metadata(manifest .. ".missing")
  eq(d, nil)
  assert(e)
  eq(count(), 0)
  reset()
end)
test("missing_cargo_does_not_spawn", function()
  local count = metadata_result({})
  vim.fn.exepath = function()
    return ""
  end
  local d, e = cargo.metadata(manifest)
  eq(d, nil)
  assert(e:find("PATH", 1, true))
  eq(count(), 0)
  reset()
end)
test("unknown_action_does_not_query", function()
  local count = metadata_result({})
  local d, e = commands.executar("unknown", manifest)
  eq(d, nil)
  assert(e)
  eq(count(), 0)
  reset()
end)
test("unsaved_source_does_not_query_or_open_terminal", function()
  local count = metadata_result({})
  vim.cmd.enew()
  vim.api.nvim_buf_set_name(0, vim.fs.dirname(manifest) .. "/src/lib.rs")
  vim.api.nvim_buf_set_lines(0, 0, -1, false, { "// unsaved" })
  local old = terminal.executar
  terminal.executar = function()
    error("terminal must not open")
  end
  local d, e = commands.executar("check", 0)
  terminal.executar = old
  eq(d, nil)
  assert(e:find("Salve", 1, true))
  eq(count(), 0)
  vim.bo.modified = false
  reset()
end)
test("invalid_reference_returns_error", function()
  local d, e = commands.executar("check", {})
  eq(d, nil)
  assert(e)
  local ctx, err = cargo.contexto(987654)
  eq(ctx, nil)
  assert(err)
end)
test("fmt_virtual_empty_rejected", function()
  local d, e = commands.argumentos("fmt_check", { manifesto = manifest, pacotes_workspace = {} }, "cargo")
  eq(d, nil)
  assert(e)
end)
test("fmt_package_only_and_never_all", function()
  local args = assert(commands.argumentos("fmt_check", { manifesto = manifest, pacote = { name = "active" } }, "cargo"))
  assert(vim.tbl_contains(args, "active"))
  assert(not vim.tbl_contains(args, "--all"))
  assert(not vim.tbl_contains(args, "--workspace"))
  eq({ args[#args - 1], args[#args] }, { "--", "--check" })
end)
for _, action in ipairs({ "check", "build", "test", "clippy" }) do
  test(action .. "_legacy_arguments_preserved", function()
    eq(
      commands.argumentos(action, { manifesto = manifest }, "cargo"),
      { "cargo", action, "--manifest-path", manifest, "--workspace" }
    )
    eq(
      commands.argumentos(action, { manifesto = manifest, pacote = { name = "a" } }, "cargo"),
      { "cargo", action, "--manifest-path", manifest }
    )
  end)
end
reset()
local failed = 0
for _, result in ipairs(results) do
  if result.status == "FALHOU" then
    failed = failed + 1
  end
end
vim.fn.writefile(
  { vim.json.encode({ suite = "unit-mocks", cases = results, failed = failed }) },
  assert(vim.env.R03_RESULT)
)
print("R03 unit mocks: " .. #results .. " cases; failures=" .. failed)
if failed > 0 then
  vim.cmd.cquit(1)
end
