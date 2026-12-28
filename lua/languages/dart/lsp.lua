local dart = require("languages.dart.sdk")()

return {
  dartls = {
    mason = false,
    enabled = dart ~= "",
    cmd = { dart, "language-server", "--protocol=lsp" },
  },
}
