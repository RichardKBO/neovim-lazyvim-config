defmodule @MODULE@.CollectionsTest do
  use ExUnit.Case, async: true

  alias @MODULE@.Collections

  test "calcula os quadrados dos números pares" do
    assert Collections.even_squares([1, 2, 3, 4]) == [4, 16]
    assert Collections.even_squares([]) == []
  end
end
