import TaskCore
import Testing

@Test func taskLifecycle() throws {
    var service = TaskService(repository: InMemoryTaskRepository())
    let task = try service.createTask(title: "  Ler ", description: " notas ")
    #expect(task.title == "Ler")
    #expect(task.description == "notas")
    #expect(service.listTasks() == [task])
    #expect(try service.getTask(task.id) == task)
    let updated = try service.updateTask(task.id, title: " Revisar ", description: "")
    #expect(updated.title == "Revisar")
    let completed = try service.toggleCompleted(task.id)
    #expect(completed.isCompleted)
    let reopened = try service.toggleCompleted(task.id)
    #expect(!reopened.isCompleted)
    try service.deleteTask(task.id)
    #expect(service.listTasks().isEmpty)
    let nextTask = try service.createTask(title: "Próxima", description: "")
    #expect(nextTask.id > task.id)
}

@Test func invalidInputPreservesState() throws {
    var service = TaskService(repository: InMemoryTaskRepository())
    let task = try service.createTask(title: "Original", description: "")
    #expect(throws: TaskError.emptyTitle) {
        try service.updateTask(task.id, title: " ", description: "")
    }
    #expect(throws: TaskError.taskNotFound(999)) { try service.deleteTask(999) }
    #expect(service.listTasks() == [task])
}
