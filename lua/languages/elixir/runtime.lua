local M = {}
local mise = vim.env.MISE_DATA_DIR or vim.fn.expand("~/.local/share/mise")

function M.executavel(tool, bin)
  local file = vim.fs.joinpath(mise, "installs", tool, "global", "bin", bin)
  if vim.fn.executable(file) == 1 then
    return vim.uv.fs_realpath(file) or file
  end
end

function M.projeto(raiz)
  return raiz
    and vim.fs.find({ ".tool-versions", "mise.toml", ".mise.toml", ".elixir-version", ".erlang-version" }, {
      path = raiz,
      upward = true,
      stop = vim.uv.os_homedir(),
    })[1]
end

return M
