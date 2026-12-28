local sqllens = vim.fn.exepath("sqllens-language-server")

return {
  sqllens = {
    mason = false,
    enabled = sqllens ~= "",
    cmd = { sqllens, "--stdio" },
    filetypes = { "sql", "mysql" },
    root_markers = { ".sqllens.json", ".git" },
    get_language_id = function(_, filetype)
      return filetype == "mysql" and "sql-mysql" or filetype
    end,
  },
}
