return {
  {
    "mfussenegger/nvim-jdtls",

    opts = function(_, opts)
      -- O runtime do servidor é independente do JDK usado pelo projeto.
      local server_home = vim.env.JDTLS_JAVA_HOME
      if not server_home or server_home == "" then
        server_home = vim.fn.expand("~/.jdks/openjdk-25.0.2")
      end
      local server_java = vim.fs.joinpath(server_home, "bin", "java")
      if vim.fn.executable(server_java) == 1 then
        table.insert(opts.cmd, "--java-executable=" .. server_java)
      end

      opts.settings = opts.settings or {}
      opts.settings.java = opts.settings.java or {}
      local project_jdk = "/usr/lib/jvm/java-21-openjdk-amd64"
      if vim.fn.executable(vim.fs.joinpath(project_jdk, "bin", "javac")) == 1 then
        opts.settings.java.configuration = opts.settings.java.configuration or {}
        opts.settings.java.configuration.runtimes = opts.settings.java.configuration.runtimes
          or { { name = "JavaSE-21", path = project_jdk } }
      end

      opts.settings.java.format = {
        enabled = true,

        settings = {
          url = vim.fs.joinpath(vim.fn.stdpath("config"), "formatters", "java-allman.xml"),

          profile = "JavaAllman",
        },
      }
    end,
  },
}
