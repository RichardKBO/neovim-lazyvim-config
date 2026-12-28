import TaskCore

@main
struct App {
    static func main() {
        let service = TaskService(repository: InMemoryTaskRepository())
        ConsoleView(controller: TaskController(service: service)).run()
    }
}
