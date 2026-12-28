defmodule @MODULE@.MixProject do
  use Mix.Project

  def project do
    [
      app: :@APP@,
      version: "0.1.0",
      elixir: "~> 1.20",
      deps: [{:plug, "~> 1.19"}, {:bandit, "~> 1.15"}, {:jason, "~> 1.4"}]
    ]
  end
end
