defmodule @MODULE@.Counter do
  @moduledoc "Contador mantido por um processo supervisionado."
  use GenServer

  def start_link(opts), do: GenServer.start_link(__MODULE__, 0, opts)
  def increment(server), do: GenServer.call(server, :increment)

  @impl true
  def init(initial), do: {:ok, initial}

  @impl true
  def handle_call(:increment, _from, count) do
    next = count + 1
    {:reply, next, next}
  end
end
