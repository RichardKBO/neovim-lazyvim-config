defmodule @MODULE@.Repositories.TaskRepository do
  @moduledoc "Contrato de armazenamento usado pelos casos de uso."

  alias @MODULE@.Models.TaskItem

  @type server :: GenServer.server()
  @type lookup :: {:ok, TaskItem.t()} | {:error, :not_found}

  @callback create(server(), String.t(), String.t()) :: {:ok, TaskItem.t()}
  @callback list(server()) :: [TaskItem.t()]
  @callback get(server(), pos_integer()) :: lookup()
  @callback update(server(), pos_integer(), (TaskItem.t() -> TaskItem.t())) :: lookup()
  @callback delete(server(), pos_integer()) :: :ok | {:error, :not_found}
end
