using TaskCrud.Models;

namespace TaskCrud.Repositories;

public sealed class InMemoryTaskRepository : ITaskRepository
{
    private readonly Dictionary<int, TaskItem> _tasks = [];
    private int _nextId = 1;

    public IReadOnlyList<TaskItem> GetAll()
    {
        return _tasks.Values.OrderBy(task => task.Id).ToArray();
    }

    public TaskItem? FindById(int id)
    {
        return _tasks.GetValueOrDefault(id);
    }

    public TaskItem Add(string title, string description)
    {
        var task = new TaskItem(_nextId++, title, description);
        _tasks.Add(task.Id, task);
        return task;
    }

    public void Update(TaskItem task)
    {
        _tasks[task.Id] = task;
    }

    public void Delete(int id)
    {
        _tasks.Remove(id);
    }
}
