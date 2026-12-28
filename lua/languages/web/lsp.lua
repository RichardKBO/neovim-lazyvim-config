local mason = vim.env.MASON or vim.fs.joinpath(vim.fn.stdpath("data"), "mason")
local vscode_servers = vim.fs.joinpath(mason, "packages", "json-lsp", "node_modules", ".bin")

local function servidor(nome)
  local executavel = vim.fs.joinpath(vscode_servers, nome)
  if vim.fn.executable(executavel) ~= 1 then
    executavel = vim.fn.exepath(nome)
  end
  return {
    mason = false,
    enabled = executavel ~= "",
    cmd = { executavel, "--stdio" },
  }
end

return {
  html = servidor("vscode-html-language-server"),
  cssls = servidor("vscode-css-language-server"),
}
