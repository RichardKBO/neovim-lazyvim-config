-- Diagnósticos em tempo real (inline error)
vim.diagnostic.config({
  virtual_text = {
    spacing = 2,
    prefix = "●",
  },
  underline = true,
  signs = true,
  update_in_insert = true,
})

-- Marcar apenas o número da linha atual em qualquer terminal.
vim.opt.cursorline = true
vim.opt.cursorlineopt = "number"
