using TaskCrud.Repositories;
using TaskCrud.Services;
using Xunit;

namespace TaskCrud.Tests;

public sealed class TaskServiceTests
{
    private static TaskService CreateService() => new(new InMemoryTaskRepository());

    [Fact]
    public void CreateTrimsTitleAndDescription()
    {
        var service = CreateService();
        var task = service.CreateTask("  Estudar  ", "  C#  ");
        Assert.Equal("Estudar", task.Title);
        Assert.Equal("C#", task.Description);
        Assert.Single(service.ListTasks());
    }

    [Theory]
    [InlineData("")]
    [InlineData(" ")]
    [InlineData("\t")]
    public void InvalidTitleDoesNotChangeRepository(string title)
    {
        var service = CreateService();
        service.CreateTask("Existente", "");
        Assert.Throws<TaskValidationException>(() => service.CreateTask(title, ""));
        Assert.Single(service.ListTasks());
    }

    [Fact]
    public void UpdateTrimsInputAndKeepsIdentity()
    {
        var service = CreateService();
        var task = service.CreateTask("Estudar", "");
        var updated = service.UpdateTask(task.Id, " Novo ", " Texto ");
        Assert.Equal(task.Id, updated.Id);
        Assert.Equal("Novo", updated.Title);
        Assert.Equal("Texto", updated.Description);
    }

    [Fact]
    public void CompletionCanBeToggledInBothDirections()
    {
        var service = CreateService();
        var task = service.CreateTask("Estudar", "");
        Assert.True(service.ToggleCompleted(task.Id).IsCompleted);
        Assert.False(service.ToggleCompleted(task.Id).IsCompleted);
    }

    [Fact]
    public void DeleteRemovesTask()
    {
        var service = CreateService();
        var task = service.CreateTask("Estudar", "");
        service.DeleteTask(task.Id);
        Assert.Empty(service.ListTasks());
    }

    [Fact]
    public void MissingTaskReportsTheDomainError()
    {
        var service = CreateService();
        Assert.Throws<TaskNotFoundException>(() => service.UpdateTask(123, "Novo", ""));
        Assert.Throws<TaskNotFoundException>(() => service.ToggleCompleted(123));
        Assert.Throws<TaskNotFoundException>(() => service.DeleteTask(123));
    }

    [Fact]
    public void GetTaskReturnsMatchingTaskAndRejectsUnknownIds()
    {
        var service = CreateService();
        var task = service.CreateTask("Estudar", "");
        Assert.Equal(task, service.GetTask(task.Id));
        Assert.Throws<TaskNotFoundException>(() => service.GetTask(999));
    }

    [Fact]
    public void RemovedIdsAreNotReused()
    {
        var service = CreateService();
        var first = service.CreateTask("Primeira", "");
        service.DeleteTask(first.Id);
        Assert.True(service.CreateTask("Segunda", "").Id > first.Id);
    }
}
