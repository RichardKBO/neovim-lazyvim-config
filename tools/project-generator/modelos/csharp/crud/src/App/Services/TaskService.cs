using TaskCrud.Models;
using TaskCrud.Repositories;

namespace TaskCrud.Services;

public sealed class TaskService(ITaskRepository repository) : ITaskUseCases
{
    public IReadOnlyList<TaskItem> ListTasks()
    {
        return repository.GetAll();
    }

    public TaskItem CreateTask(string title, string description)
    {
        return repository.Add(ValidateTitle(title), description.Trim());
    }

    public TaskItem UpdateTask(int id, string title, string description)
    {
        var currentTask = GetTask(id);
        var updatedTask = currentTask.With(
            title: ValidateTitle(title),
            description: description.Trim());

        repository.Update(updatedTask);
        return updatedTask;
    }

    public TaskItem ToggleCompleted(int id)
    {
        var currentTask = GetTask(id);
        var updatedTask = currentTask.With(isCompleted: !currentTask.IsCompleted);

        repository.Update(updatedTask);
        return updatedTask;
    }

    public void DeleteTask(int id)
    {
        GetTask(id);
        repository.Delete(id);
    }

    public TaskItem GetTask(int id)
    {
        return repository.FindById(id) ?? throw new TaskNotFoundException(id);
    }

    private static string ValidateTitle(string title)
    {
        var cleanTitle = title.Trim();
        if (cleanTitle.Length == 0)
        {
            throw new TaskValidationException("O título não pode ficar vazio.");
        }

        return cleanTitle;
    }
}
