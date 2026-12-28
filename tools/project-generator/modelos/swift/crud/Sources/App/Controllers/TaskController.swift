import TaskCore

final class TaskController {
    private var service: TaskService

    init(service: TaskService) {
        self.service = service
    }

    func listTasks() -> [Task] { service.listTasks() }
    func getTask(_ id: Int) throws -> Task { try service.getTask(id) }
    func createTask(_ title: String, _ description: String) throws -> Task {
        try service.createTask(title: title, description: description)
    }
    func updateTask(_ id: Int, _ title: String, _ description: String) throws -> Task {
        try service.updateTask(id, title: title, description: description)
    }
    func toggleCompleted(_ id: Int) throws -> Task { try service.toggleCompleted(id) }
    func deleteTask(_ id: Int) throws { try service.deleteTask(id) }
}
