local function abrir(comando, titulo)
  if vim.fn.executable(comando) ~= 1 then
    vim.notify(titulo .. " não está disponível no PATH.", vim.log.levels.WARN)
    return
  end

  Snacks.terminal.toggle({ comando }, {
    win = {
      position = "float",
      width = 0.60,
      height = 0.45,
      border = "rounded",
      title = titulo,
      title_pos = "center",
    },
  })
end

return {
  {
    "folke/snacks.nvim",
    keys = {
      { "<leader>aa", function() abrir("copilot", "GitHub Copilot") end, desc = "GitHub Copilot" },
      { "<leader>ac", function() abrir("codex", "Codex") end, desc = "Codex" },
    },
  },
}
