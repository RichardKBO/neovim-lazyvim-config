namespace TaskCrud.Models;

public sealed record TaskItem(
    int Id,
    string Title,
    string Description,
    bool IsCompleted = false)
{
    public TaskItem With(
        string? title = null,
        string? description = null,
        bool? isCompleted = null)
    {
        return this with
        {
            Title = title ?? Title,
            Description = description ?? Description,
            IsCompleted = isCompleted ?? IsCompleted
        };
    }
}
