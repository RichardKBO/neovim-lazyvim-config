-- Integracao com Cargo instalado, somente sobre fixtures isoladas fornecidas pelo harness.
local root = assert(vim.env.R03_FIXTURES)
vim.opt.rtp:prepend(assert(vim.env.R03_REPO))
package.path = assert(vim.env.R03_REPO) .. "/lua/?.lua;" .. vim.env.R03_REPO .. "/lua/?/init.lua;" .. package.path
local cargo = require("languages.rust.cargo")
local commands = require("languages.rust.commands")
assert(debug.getinfo(commands.argumentos, "S").source == "@" .. vim.env.R03_REPO .. "/lua/languages/rust/commands.lua")
local results = {}
local function test(name, fn)
  if vim.env.R03_CASE and not name:find(vim.env.R03_CASE, 1, true) then
    return
  end
  local ok, data = pcall(fn)
  results[#results + 1] = {
    name = name,
    status = ok and "APROVADO" or "FALHOU",
    data = ok and data or nil,
    error = not ok and tostring(data) or nil,
  }
end
local function read(path)
  local f = assert(io.open(path, "rb"))
  local s = f:read("*a")
  f:close()
  return s
end
local function write(path, s)
  local f = assert(io.open(path, "wb"))
  f:write(s)
  f:close()
end
local function fingerprint()
  local d = {}
  for _, pattern in ipairs({ "**/*.rs", "**/Cargo.toml", "**/Cargo.lock" }) do
    for _, file in ipairs(vim.fn.globpath(root, pattern, false, true)) do
      if not file:find("/target/", 1, true) then
        d[file] = vim.fn.sha256(read(file))
      end
    end
  end
  return d
end
local function dirty(path, fn)
  local original = read(path)
  write(path, "// deliberately badly formatted\n" .. original .. "\npub fn r03_unformatted( )->i32{1}\n")
  local ok, r = pcall(fn)
  write(path, original)
  if not ok then
    error(r)
  end
  return r
end
local function fmt(reference, expected)
  local before = fingerprint()
  local ctx, err, info = cargo.contexto(reference)
  assert(ctx, err)
  local args = assert(commands.argumentos("fmt_check", ctx, vim.fn.exepath("cargo")))
  local r = vim.system(args, { text = true, cwd = ctx.diretorio, timeout = 15000 }):wait()
  assert(r.code == expected, vim.inspect({ args = args, expected = expected, result = r }))
  assert(vim.deep_equal(before, fingerprint()), "fmt check changed source, manifest or lock")
  return { command = args, code = r.code, stdout = r.stdout, stderr = r.stderr, query = info, preserved = true }
end
local a, b, c, d = root .. "/A biblioteca", root .. "/B aplicacao", root .. "/C virtual", root .. "/C raiz"
for _, entry in ipairs({
  { "independent", a },
  { "consumer", b },
  { "virtual", c },
  { "member", c .. "/app" },
  { "root_package", d },
  { "root_member", d .. "/member" },
}) do
  test("fmt_clean_" .. entry[1], function()
    return fmt(entry[2] .. "/Cargo.toml", 0)
  end)
end
for _, entry in ipairs({
  { "independent", a .. "/src/nested/child.rs", a },
  { "consumer", b .. "/src/main.rs", b },
  { "virtual_non_default_member", c .. "/tool/src/main.rs", c },
  { "member", c .. "/app/src/main.rs", c .. "/app" },
  { "root_package", d .. "/src/main.rs", d },
  { "root_member", d .. "/member/src/lib.rs", d .. "/member" },
}) do
  test("fmt_dirty_" .. entry[1], function()
    return dirty(entry[2], function()
      return fmt(entry[3] .. "/Cargo.toml", 1)
    end)
  end)
end
for _, entry in ipairs({ { "consumer", b }, { "virtual", c }, { "member", c .. "/app" }, { "root_package", d } }) do
  test("external_path_excluded_" .. entry[1], function()
    return dirty(a .. "/src/nested/child.rs", function()
      return fmt(entry[2] .. "/Cargo.toml", 0)
    end)
  end)
end
test("member_does_not_check_sibling", function()
  return dirty(c .. "/core/src/lib.rs", function()
    return fmt(c .. "/app/Cargo.toml", 0)
  end)
end)
test("root_package_does_not_check_other_members", function()
  return dirty(d .. "/member/src/lib.rs", function()
    return fmt(d .. "/Cargo.toml", 0)
  end)
end)
-- Contexto real com cwd divergente e alternancia de buffers, sem iniciar LSP.
vim.cmd.cd(d)
local ids = {}
for _, entry in ipairs({
  { "A", a .. "/src/lib.rs", "library_a" },
  { "B", b .. "/src/main.rs", "application_b" },
  { "A_return", a .. "/src/lib.rs", "library_a" },
}) do
  test("context_buffer_" .. entry[1], function()
    vim.cmd.edit(vim.fn.fnameescape(entry[2]))
    local buf = vim.api.nvim_get_current_buf()
    local ctx, err = cargo.contexto(buf)
    assert(ctx, err)
    assert(ctx.pacote.name == entry[3])
    assert(ctx.referencia.buffer == buf)
    assert(ctx.referencia.cwd == d and ctx.referencia.origem == "buffer")
    assert(#ctx.targets > 0)
    ids[#ids + 1] = ctx.pacote.id
    return { package = ctx.pacote.name, reference = ctx.referencia, targets = ctx.targets }
  end)
end
test("context_virtual_and_members", function()
  local ctx = assert(cargo.contexto(c .. "/Cargo.toml"))
  assert(ctx.manifesto_virtual and ctx.pacote == nil and #ctx.targets == 0 and #ctx.pacotes_workspace == 3)
  assert(ctx.workspace_root == c)
  assert(ctx.pacotes_workspace[1].name == "workspace_app")
  return {
    members = vim.tbl_map(function(p)
      return p.name
    end, ctx.pacotes_workspace),
    virtual = ctx.manifesto_virtual,
  }
end)
test("context_unnamed_uses_cwd", function()
  vim.cmd.enew()
  vim.cmd.cd(c)
  local ctx = assert(cargo.contexto())
  assert(ctx.referencia.origem == "cwd" and ctx.manifesto_virtual)
  return ctx.referencia
end)
test("context_relative_and_symlink", function()
  vim.cmd.cd(root)
  local rel = assert(cargo.contexto("B aplicacao/src/main.rs"))
  local link = assert(cargo.contexto(root .. "/B-link/src/main.rs"))
  assert(rel.manifesto == link.manifesto and rel.pacote.name == "application_b")
  assert(ids[1] == ids[3])
  return { relative = rel.manifesto, link = link.manifesto }
end)
test("context_missing", function()
  local ctx, err = cargo.contexto(root .. "/empty/unassociated.rs")
  assert(not ctx and err:find("Nenhum Cargo.toml", 1, true))
  return { error = err }
end)
test("metadata_invalid_manifest", function()
  local before = fingerprint()
  local data, err, info = cargo.metadata(root .. "/invalid/Cargo.toml")
  assert(not data and info.code == 101 and err:find("Erro do Cargo", 1, true))
  assert(vim.deep_equal(before, fingerprint()))
  return { error = err, info = info }
end)
test("metadata_missing_lock_and_uncached_registry_without_effects", function()
  local dir = root .. "/metadata-probe"
  local before = fingerprint()
  assert(vim.fn.filereadable(dir .. "/Cargo.lock") == 0)
  local data, err, info = cargo.metadata(dir .. "/Cargo.toml")
  assert(data, err)
  assert(info.code == 0 and data.resolve == vim.NIL)
  assert(vim.fn.filereadable(dir .. "/Cargo.lock") == 0)
  assert(vim.deep_equal(before, fingerprint()))
  local formatting = fmt(dir .. "/Cargo.toml", 0)
  assert(vim.fn.filereadable(dir .. "/Cargo.lock") == 0)
  return { info = info, lock_created = false, resolved_dependencies = false, formatting = formatting }
end)
test("timeout_real_process_surrogate", function()
  local old = vim.fn.exepath
  vim.fn.exepath = function(name)
    return name == "cargo" and vim.env.R03_SLOW_CARGO or old(name)
  end
  local start = vim.uv.hrtime()
  local data, err, info = cargo.metadata(a .. "/Cargo.toml", { timeout_ms = 50 })
  local elapsed = (vim.uv.hrtime() - start) / 1e6
  vim.fn.exepath = old
  assert(not data and info.code == 124 and info.tipo == "timeout" and elapsed < 1000)
  return { error = err, info = info, elapsed_ms = elapsed, classification = "real subprocess, simulated Cargo latency" }
end)
-- Regressao real dos quatro comandos, com a composicao existente preservada.
for _, scope in ipairs({ { "package", b }, { "workspace", c } }) do
  for _, action in ipairs({ "check", "build", "test", "clippy" }) do
    test("regression_" .. scope[1] .. "_" .. action, function()
      local ctx = assert(cargo.contexto(scope[2] .. "/Cargo.toml"))
      local args = assert(commands.argumentos(action, ctx, vim.fn.exepath("cargo")))
      local r = vim.system(args, { text = true, cwd = ctx.diretorio, timeout = 30000 }):wait()
      assert(r.code == 0, vim.inspect(r))
      return { command = args, code = r.code, stdout = r.stdout, stderr = r.stderr }
    end)
  end
end
local failed = 0
for _, result in ipairs(results) do
  if result.status == "FALHOU" then
    failed = failed + 1
  end
end
vim.fn.writefile(
  { vim.json.encode({ suite = "real-cargo", cases = results, failed = failed }) },
  assert(vim.env.R03_RESULT)
)
print("R03 real Cargo: " .. #results .. " cases; failures=" .. failed)
if failed > 0 then
  vim.cmd.cquit(1)
end
