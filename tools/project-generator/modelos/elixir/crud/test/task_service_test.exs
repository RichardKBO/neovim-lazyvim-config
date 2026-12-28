defmodule @MODULE@.TaskServiceTest do
  use ExUnit.Case, async: true

  alias @MODULE@.Models.TaskItem
  alias @MODULE@.Repositories.InMemoryTaskRepository, as: Repository
  alias @MODULE@.Services.TaskService

  setup do
    server = start_supervised!({Repository, []})
    %{service: TaskService.new(Repository, server)}
  end

  test "cria uma tarefa pendente com dados normalizados", %{service: service} do
    assert {:ok, %TaskItem{id: 1, title: "Estudar", description: "Elixir", completed: false}} =
             TaskService.create_task(service, " Estudar ", " Elixir ")
  end

  test "recusa título em branco sem criar registro", %{service: service} do
    assert {:error, :title_required} = TaskService.create_task(service, "  ", "")
    assert TaskService.list_tasks(service) == []
  end

  test "lista em ordem de criação", %{service: service} do
    first = create_task(service)
    second = create_task(service)
    assert TaskService.list_tasks(service) == [first, second]
  end

  test "consulta a tarefa pelo ID e sinaliza ausência", %{service: service} do
    task = create_task(service)
    assert TaskService.get_task(service, task.id) == {:ok, task}
    assert TaskService.get_task(service, task.id + 1) == {:error, :not_found}
  end

  test "edita os dados preservando a conclusão", %{service: service} do
    task = create_task(service)
    assert {:ok, %TaskItem{completed: true}} = TaskService.toggle_completed(service, task.id)

    assert {:ok, %TaskItem{title: "Revisar", description: "OTP", completed: true}} =
             TaskService.update_task(service, task.id, " Revisar ", " OTP ")
  end

  test "recusa edição inválida sem alterar a tarefa", %{service: service} do
    task = create_task(service)
    assert {:error, :title_required} = TaskService.update_task(service, task.id, "", "Outro")
    assert TaskService.get_task(service, task.id) == {:ok, task}
  end

  test "conclui e reabre a tarefa", %{service: service} do
    task = create_task(service)
    assert {:ok, %TaskItem{completed: true}} = TaskService.toggle_completed(service, task.id)
    assert {:ok, %TaskItem{completed: false}} = TaskService.toggle_completed(service, task.id)
  end

  test "exclui a tarefa e preserva a sequência dos IDs", %{service: service} do
    task = create_task(service)
    assert :ok = TaskService.delete_task(service, task.id)
    assert {:error, :not_found} = TaskService.get_task(service, task.id)
    assert create_task(service).id == task.id + 1
  end

  test "sinaliza ausência em operações de escrita", %{service: service} do
    assert {:error, :not_found} = TaskService.update_task(service, 42, "Estudar", "")
    assert {:error, :not_found} = TaskService.toggle_completed(service, 42)
    assert {:error, :not_found} = TaskService.delete_task(service, 42)
  end

  test "criações simultâneas recebem IDs únicos", %{service: service} do
    ids =
      1..12
      |> Task.async_stream(fn _ -> create_task(service).id end, max_concurrency: 4)
      |> Enum.map(fn {:ok, id} -> id end)

    assert Enum.sort(ids) == Enum.to_list(1..12)
  end

  defp create_task(service) do
    {:ok, task} = TaskService.create_task(service, "Estudar", "Elixir")
    task
  end
end
