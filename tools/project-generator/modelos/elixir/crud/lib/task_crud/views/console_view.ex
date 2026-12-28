defmodule @MODULE@.Views.ConsoleView do
  @moduledoc "Menu e mensagens da interface de terminal."

  alias @MODULE@.Controllers.TaskController

  def run(service) do
    IO.puts("CRUD de tarefas — MVC + SOLID")
    IO.puts("Os dados existem somente enquanto este programa estiver aberto.")
    menu(service)
  catch
    :input_closed -> IO.puts("\nAté logo!")
  end

  defp menu(service) do
    IO.write("""

      1. Listar tarefas
      2. Criar tarefa
      3. Editar tarefa
      4. Alternar conclusão
      5. Excluir tarefa
      6. Consultar por ID
      0. Sair

    """)

    case read("Escolha uma opção: ") do
      "0" ->
        IO.puts("\nAté logo!")

      option ->
        option |> dispatch(service) |> show_error()
        menu(service)
    end
  end

  defp dispatch("1", service) do
    case TaskController.list_tasks(service) do
      [] ->
        IO.puts("\nNenhuma tarefa cadastrada.")

      tasks ->
        IO.puts("\nTarefas:")
        Enum.each(tasks, &print_task/1)
    end
  end

  defp dispatch("2", service) do
    title = read("Título: ")
    description = read("Descrição (opcional): ")

    with {:ok, task} <- TaskController.create_task(service, title, description) do
      IO.puts("\nTarefa #{task.id} criada.")
    end
  end

  defp dispatch("3", service) do
    with {:ok, id} <- read_id(),
         {:ok, task} <- TaskController.get_task(service, id) do
      print_task(task)
      title = read("Novo título: ")
      description = read("Nova descrição (opcional): ")

      with {:ok, updated} <- TaskController.update_task(service, id, title, description) do
        IO.puts("\nTarefa #{updated.id} atualizada.")
      end
    end
  end

  defp dispatch("4", service) do
    with {:ok, id} <- read_id(),
         {:ok, task} <- TaskController.toggle_completed(service, id) do
      IO.puts("\nTarefa #{id} #{status(task)}.")
    end
  end

  defp dispatch("5", service) do
    with {:ok, id} <- read_id(),
         {:ok, _task} <- TaskController.get_task(service, id) do
      if String.downcase(read("Excluir a tarefa #{id}? (s/N): ")) == "s" do
        with :ok <- TaskController.delete_task(service, id) do
          IO.puts("\nTarefa #{id} excluída.")
        end
      else
        IO.puts("\nExclusão cancelada.")
      end
    end
  end

  defp dispatch("6", service) do
    with {:ok, id} <- read_id(),
         {:ok, task} <- TaskController.get_task(service, id) do
      print_task(task)
    end
  end

  defp dispatch(_option, _service), do: IO.puts("\nOpção inválida. Escolha de 0 a 6.")

  defp read_id do
    case "ID da tarefa: " |> read() |> Integer.parse() do
      {id, ""} when id > 0 -> {:ok, id}
      _ -> {:error, :invalid_id}
    end
  end

  defp read(prompt) do
    case IO.gets(prompt) do
      value when is_binary(value) -> String.trim(value)
      _ -> throw(:input_closed)
    end
  end

  defp print_task(task) do
    IO.puts("\n[#{task.id}] #{task.title} — #{status(task)}")
    description = if task.description == "", do: "Sem descrição", else: task.description
    IO.puts("    #{description}")
  end

  defp status(%{completed: true}), do: "concluída"
  defp status(%{completed: false}), do: "pendente"

  defp show_error({:error, :not_found}), do: IO.puts("\nTarefa não encontrada.")
  defp show_error({:error, :invalid_id}), do: IO.puts("\nDigite um ID numérico positivo.")
  defp show_error({:error, :title_required}), do: IO.puts("\nO título é obrigatório.")
  defp show_error(:ok), do: :ok
end
