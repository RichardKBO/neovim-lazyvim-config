defmodule @MODULE@.Repositories.InMemoryTaskRepository do
  @moduledoc "Armazena tarefas em um GenServer supervisionado."
  @behaviour @MODULE@.Repositories.TaskRepository

  use GenServer

  alias @MODULE@.Models.TaskItem

  def start_link(opts), do: GenServer.start_link(__MODULE__, :empty, opts)

  @impl true
  def create(server, title, description), do: GenServer.call(server, {:create, title, description})

  @impl true
  def list(server), do: GenServer.call(server, :list)

  @impl true
  def get(server, id), do: GenServer.call(server, {:get, id})

  @impl true
  def update(server, id, edit), do: GenServer.call(server, {:update, id, edit})

  @impl true
  def delete(server, id), do: GenServer.call(server, {:delete, id})

  @impl true
  def init(:empty), do: {:ok, %{next_id: 1, tasks: %{}}}

  @impl true
  def handle_call({:create, title, description}, _from, state) do
    task = %TaskItem{id: state.next_id, title: title, description: description}
    next = %{state | next_id: task.id + 1, tasks: Map.put(state.tasks, task.id, task)}
    {:reply, {:ok, task}, next}
  end

  def handle_call(:list, _from, state) do
    tasks = state.tasks |> Map.values() |> Enum.sort_by(& &1.id)
    {:reply, tasks, state}
  end

  def handle_call({:get, id}, _from, state) do
    {:reply, find(state.tasks, id), state}
  end

  def handle_call({:update, id, edit}, _from, state) do
    case find(state.tasks, id) do
      {:ok, task} ->
        updated = edit.(task)
        next = %{state | tasks: Map.replace!(state.tasks, id, updated)}
        {:reply, {:ok, updated}, next}

      error ->
        {:reply, error, state}
    end
  end

  def handle_call({:delete, id}, _from, state) do
    case Map.pop(state.tasks, id) do
      {nil, _tasks} -> {:reply, {:error, :not_found}, state}
      {_task, remaining} -> {:reply, :ok, %{state | tasks: remaining}}
    end
  end

  defp find(tasks, id) do
    case Map.fetch(tasks, id) do
      {:ok, task} -> {:ok, task}
      :error -> {:error, :not_found}
    end
  end
end
