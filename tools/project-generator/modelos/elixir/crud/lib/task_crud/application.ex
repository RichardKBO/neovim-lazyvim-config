defmodule @MODULE@.Application do
  @moduledoc false
  use Application

  alias @MODULE@.Repositories.InMemoryTaskRepository

  @impl true
  def start(_type, _args) do
    Supervisor.start_link(
      [{InMemoryTaskRepository, name: InMemoryTaskRepository}],
      strategy: :one_for_one,
      name: @MODULE@.Supervisor
    )
  end
end
