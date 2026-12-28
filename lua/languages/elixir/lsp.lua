local expert = vim.fn.exepath("expert")
local runtime = require("languages.elixir.runtime")

return {
  expert = {
    mason = false,
    enabled = expert ~= "",
    cmd = { expert, "--stdio" },
    settings = {
      expert = { autoFetchDependencies = false },
    },
    before_init = function(_, config)
      if runtime.projeto(config.root_dir) then
        return
      end
      config.settings.expert.elixirExecutablePath = runtime.executavel("elixir", "elixir")
      config.settings.expert.erlangExecutablePath = runtime.executavel("erlang", "erl")
    end,
  },
}
