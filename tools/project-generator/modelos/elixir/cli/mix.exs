defmodule @MODULE@.MixProject do
  use Mix.Project

  def project do
    [
      app: :@APP@,
      version: "0.1.0",
      elixir: "~> 1.20",
      escript: [main_module: @MODULE@.CLI],
      deps: []
    ]
  end
end
