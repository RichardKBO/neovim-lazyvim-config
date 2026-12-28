using TaskCrud.Models;
using TaskCrud.Services;

namespace TaskCrud.Controllers;

public sealed class TaskController(ITaskUseCases service)
{
    public IReadOnlyList<TaskItem> ListTasks() => service.ListTasks();

    public TaskItem GetTask(int id) => service.GetTask(id);

    public TaskItem CreateTask(string title, string description) =>
        service.CreateTask(title, description);

    public TaskItem UpdateTask(int id, string title, string description) =>
        service.UpdateTask(id, title, description);

    public TaskItem ToggleCompleted(int id) => service.ToggleCompleted(id);

    public void DeleteTask(int id) => service.DeleteTask(id);
}
