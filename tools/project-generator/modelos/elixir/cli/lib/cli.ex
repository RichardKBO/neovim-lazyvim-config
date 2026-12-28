defmodule @MODULE@.CLI do
  @moduledoc "Ponto de entrada do aplicativo de terminal."

  def main(args), do: args |> message() |> IO.puts()

  def message([]), do: "Olá, Elixir!"
  def message(args), do: "Olá, #{Enum.join(args, " ")}!"
end
