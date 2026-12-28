return function()
  local dart = vim.fn.exepath("dart")
  if dart ~= "" then
    local bin = vim.fs.dirname(vim.uv.fs_realpath(dart) or dart)
    local sdk = vim.fs.joinpath(bin, "cache", "dart-sdk", "bin", "dart")
    if vim.fn.executable(sdk) == 1 then
      return sdk
    end
  end
  return dart
end
