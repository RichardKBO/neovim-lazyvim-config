public protocol TaskRepository {
    func getAll() -> [Task]
    func findById(_ id: Int) -> Task?
    mutating func add(title: String, description: String) -> Task
    mutating func update(_ task: Task)
    mutating func delete(_ id: Int)
}

public struct InMemoryTaskRepository: TaskRepository {
    private var tasks: [Int: Task] = [:]
    private var nextId = 1

    public init() {}

    public func getAll() -> [Task] {
        tasks.values.sorted { $0.id < $1.id }
    }

    public func findById(_ id: Int) -> Task? {
        tasks[id]
    }

    public mutating func add(title: String, description: String) -> Task {
        let task = Task(id: nextId, title: title, description: description)
        tasks[nextId] = task
        nextId += 1
        return task
    }

    public mutating func update(_ task: Task) {
        tasks[task.id] = task
    }

    public mutating func delete(_ id: Int) {
        tasks.removeValue(forKey: id)
    }
}
