defmodule @MODULE@.Services.TaskService do
  @moduledoc "Valida as entradas e aplica as regras sem depender do terminal."

  @enforce_keys [:repository, :server]
  defstruct [:repository, :server]

  def new(repository, server), do: %__MODULE__{repository: repository, server: server}

  def create_task(%__MODULE__{} = service, title, description) do
    with {:ok, title} <- normalize_title(title) do
      service.repository.create(service.server, title, String.trim(description))
    end
  end

  def list_tasks(%__MODULE__{} = service), do: service.repository.list(service.server)

  def get_task(%__MODULE__{} = service, id), do: service.repository.get(service.server, id)

  def update_task(%__MODULE__{} = service, id, title, description) do
    with {:ok, title} <- normalize_title(title) do
      description = String.trim(description)

      service.repository.update(service.server, id, fn task ->
        %{task | title: title, description: description}
      end)
    end
  end

  def toggle_completed(%__MODULE__{} = service, id) do
    service.repository.update(service.server, id, fn task ->
      %{task | completed: not task.completed}
    end)
  end

  def delete_task(%__MODULE__{} = service, id), do: service.repository.delete(service.server, id)

  defp normalize_title(title) do
    case String.trim(title) do
      "" -> {:error, :title_required}
      normalized -> {:ok, normalized}
    end
  end
end
