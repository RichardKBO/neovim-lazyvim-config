defmodule @MODULE@.Application do
  @moduledoc false
  use Application

  @impl true
  def start(_type, _args) do
    Supervisor.start_link(
      [{@MODULE@.Counter, name: @MODULE@.Counter}],
      strategy: :one_for_one,
      name: @MODULE@.Supervisor
    )
  end
end
