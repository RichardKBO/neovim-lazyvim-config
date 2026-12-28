local mason = vim.env.MASON or vim.fs.joinpath(vim.fn.stdpath("data"), "mason")
local zls = vim.fs.joinpath(mason, "bin", "zls")

return {
  zls = {
    -- Instalação explícita com versão fixada pelo Mason.
    mason = false,
    enabled = vim.fn.executable(zls) == 1 and vim.fn.executable("zig") == 1,
    cmd = { zls },
  },
}
