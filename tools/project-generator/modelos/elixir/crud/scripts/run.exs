
alias @MODULE@.Repositories.InMemoryTaskRepository
alias @MODULE@.Services.TaskService
alias @MODULE@.Views.ConsoleView

service = TaskService.new(InMemoryTaskRepository, InMemoryTaskRepository)
ConsoleView.run(service)
