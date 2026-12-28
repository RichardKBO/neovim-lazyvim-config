local M = {}

function M.root()
  local root = vim.env.NVIM_PROJECTS_ROOT
  if not root or root == "" then
    root = vim.fs.joinpath(vim.uv.os_homedir(), "nvim", "Projetos")
  end
  return root
end

function M.projects(language)
  return vim.fs.joinpath(M.root(), language)
end

return M
