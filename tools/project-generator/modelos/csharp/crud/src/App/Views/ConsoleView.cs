using TaskCrud.Controllers;
using TaskCrud.Models;
using TaskCrud.Services;

namespace TaskCrud.Views;

public sealed class ConsoleView(TaskController controller)
{
    public void Run()
    {
        Console.WriteLine("CRUD de tarefas — MVC + SOLID");
        Console.WriteLine("Os dados existem somente enquanto este programa estiver aberto.");

        while (true)
        {
            ShowMenu();
            Console.Write("Escolha uma opção: ");
            var option = Console.ReadLine()?.Trim();

            if (option is null or "0")
            {
                Console.WriteLine("\nAté logo!");
                return;
            }

            try
            {
                HandleOption(option);
            }
            catch (TaskValidationException exception)
            {
                Console.WriteLine($"\nErro: {exception.Message}");
            }
            catch (TaskNotFoundException exception)
            {
                Console.WriteLine($"\nErro: {exception.Message}");
            }

        }
    }

    private void HandleOption(string option)
    {
        switch (option)
        {
            case "1":
                ListTasks();
                break;
            case "2":
                CreateTask();
                break;
            case "3":
                UpdateTask();
                break;
            case "4":
                ToggleCompleted();
                break;
            case "5":
                DeleteTask();
                break;
            case "6":
                PrintTask(controller.GetTask(ReadId()));
                break;
            default:
                Console.WriteLine("\nOpção inválida. Escolha de 0 a 6.");
                break;
        }
    }

    private static void ShowMenu()
    {
        Console.WriteLine(
            """

              1. Listar tarefas
              2. Criar tarefa
              3. Editar tarefa
              4. Alternar conclusão
              5. Excluir tarefa
              6. Consultar por ID
              0. Sair

            """);
    }

    private void ListTasks()
    {
        var tasks = controller.ListTasks();
        if (tasks.Count == 0)
        {
            Console.WriteLine("\nNenhuma tarefa cadastrada.");
            return;
        }

        Console.WriteLine("\nTarefas:");
        foreach (var task in tasks)
        {
            PrintTask(task);
        }
    }

    private void CreateTask()
    {
        var title = ReadRequired("Título: ");
        Console.Write("Descrição (opcional): ");
        var description = Console.ReadLine();
        if (description is null) return;
        var task = controller.CreateTask(title, description);

        Console.WriteLine($"\nTarefa {task.Id} criada.");
    }

    private void UpdateTask()
    {
        var id = ReadId();
        var task = controller.GetTask(id);

        Console.WriteLine($"\nAtual: {task.Title} — {task.Description}");
        var title = ReadRequired("Novo título: ");
        Console.Write("Nova descrição (opcional): ");
        var description = Console.ReadLine();
        if (description is null) return;

        controller.UpdateTask(id, title, description);
        Console.WriteLine($"\nTarefa {id} atualizada.");
    }

    private void ToggleCompleted()
    {
        var id = ReadId();
        controller.ToggleCompleted(id);
        Console.WriteLine($"\nStatus da tarefa {id} atualizado.");
    }

    private void DeleteTask()
    {
        var id = ReadId();
        Console.Write($"Excluir a tarefa {id}? (s/N): ");
        var confirmation = Console.ReadLine()?.Trim();

        if (!string.Equals(confirmation, "s", StringComparison.OrdinalIgnoreCase))
        {
            Console.WriteLine("\nExclusão cancelada.");
            return;
        }

        controller.DeleteTask(id);
        Console.WriteLine($"\nTarefa {id} excluída.");
    }

    private int ReadId()
    {
        var value = ReadRequired("ID da tarefa: ");
        if (!int.TryParse(value, out var id) || id <= 0)
        {
            throw new TaskValidationException("Digite um ID numérico positivo.");
        }

        return id;
    }

    private static string ReadRequired(string prompt)
    {
        Console.Write(prompt);
        var value = Console.ReadLine()?.Trim() ?? string.Empty;
        if (value.Length == 0)
        {
            throw new TaskValidationException("Este campo é obrigatório.");
        }

        return value;
    }

    private static void PrintTask(TaskItem task)
    {
        var status = task.IsCompleted ? "concluída" : "pendente";
        Console.WriteLine($"\n[{task.Id}] {task.Title} — {status}");
        Console.WriteLine($"    {(task.Description.Length == 0 ? "Sem descrição" : task.Description)}");
    }
}
