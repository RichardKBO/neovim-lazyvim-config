defmodule @MODULE@.Collections do
  @moduledoc "Exemplo de pipelines aplicados a uma coleção."

  def even_squares(numbers) do
    numbers
    |> Enum.filter(&(rem(&1, 2) == 0))
    |> Enum.map(&(&1 * &1))
  end
end
