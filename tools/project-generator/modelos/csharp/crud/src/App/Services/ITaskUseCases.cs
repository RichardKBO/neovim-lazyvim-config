using TaskCrud.Models;

namespace TaskCrud.Services;

public interface ITaskUseCases
{
    IReadOnlyList<TaskItem> ListTasks();
    TaskItem GetTask(int id);
    TaskItem CreateTask(string title, string description);
    TaskItem UpdateTask(int id, string title, string description);
    TaskItem ToggleCompleted(int id);
    void DeleteTask(int id);
}
