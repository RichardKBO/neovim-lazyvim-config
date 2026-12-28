defmodule @MODULE@.CLITest do
  use ExUnit.Case, async: true

  alias @MODULE@.CLI

  test "formata os argumentos do terminal" do
    assert CLI.message([]) == "Olá, Elixir!"
    assert CLI.message(["Ana", "Silva"]) == "Olá, Ana Silva!"
  end
end
