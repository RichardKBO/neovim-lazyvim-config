defmodule @MODULE@.CounterTest do
  use ExUnit.Case, async: true

  alias @MODULE@.Counter

  test "mantém o estado entre chamadas" do
    counter = start_supervised!({Counter, []})
    assert Counter.increment(counter) == 1
    assert Counter.increment(counter) == 2
  end
end
