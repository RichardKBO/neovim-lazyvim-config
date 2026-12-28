using TaskCrud.Controllers;
using TaskCrud.Repositories;
using TaskCrud.Services;
using TaskCrud.Views;

namespace TaskCrud;

internal static class Program
{
    static void Main()
    {
        ITaskRepository repository = new InMemoryTaskRepository();
        ITaskUseCases service = new TaskService(repository);
        var controller = new TaskController(service);
        var view = new ConsoleView(controller);

        view.Run();
    }
}
