using TaskCrud.Models;

namespace TaskCrud.Repositories;

public interface ITaskRepository
{
    IReadOnlyList<TaskItem> GetAll();
    TaskItem? FindById(int id);
    TaskItem Add(string title, string description);
    void Update(TaskItem task);
    void Delete(int id);
}
