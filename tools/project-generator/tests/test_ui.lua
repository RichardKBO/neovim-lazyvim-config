local config = assert(vim.env.NVIM_TEST_CONFIG)
package.path = table.concat({
  vim.fs.joinpath(config, "lua", "?.lua"),
  vim.fs.joinpath(config, "lua", "?", "init.lua"),
  package.path,
}, ";")

local original_stdpath = vim.fn.stdpath
vim.fn.stdpath = function(kind)
  if kind == "config" then
    return config
  end
  return original_stdpath(kind)
end

local selections = {}
vim.ui.select = function(items, options, callback)
  table.insert(selections, { items = items, options = options })
  callback(nil)
end

local generator = require("config.project_generator")
for language, expected in pairs({
  java = { "spring-rest", "quarkus" },
  csharp = { "razor", "avalonia" },
  dart = { "shelf", "flutter-web" },
  elixir = { "phoenix", "phoenix-live" },
  javascript = { "react", "next" },
  php = { "laravel", "symfony-web" },
  python = { "fastapi", "django" },
  ruby = { "rails", "rails-web" },
  typescript = { "react", "vite" },
}) do
  selections = {}
  generator.open(language)
  assert(#selections == 1, "expected one model picker for " .. language)
  local ids = {}
  for _, item in ipairs(selections[1].items) do
    if item.dir then
      ids[item.dir] = true
    end
  end
  for _, id in ipairs(expected) do
    assert(ids[id], "missing " .. language .. "/" .. id)
  end
end

selections = {}
generator.open("cpp")
assert(#selections == 1, "existing C++ picker was changed")
assert(#selections[1].items >= 2, "existing C++ actions are missing")
