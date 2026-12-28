import Foundation

public enum TaskError: Error, Equatable, CustomStringConvertible {
    case emptyTitle
    case taskNotFound(Int)

    public var description: String {
        switch self {
        case .emptyTitle: "O título não pode ficar vazio."
        case .taskNotFound(let id): "A tarefa \(id) não existe."
        }
    }
}

public struct TaskService {
    private var repository: any TaskRepository

    public init(repository: any TaskRepository) {
        self.repository = repository
    }

    public func listTasks() -> [Task] {
        repository.getAll()
    }

    public func getTask(_ id: Int) throws -> Task {
        guard let task = repository.findById(id) else {
            throw TaskError.taskNotFound(id)
        }
        return task
    }

    public mutating func createTask(title: String, description: String) throws -> Task {
        repository.add(
            title: try validateTitle(title),
            description: description.trimmingCharacters(in: .whitespacesAndNewlines))
    }

    public mutating func updateTask(_ id: Int, title: String, description: String) throws -> Task {
        var task = try getTask(id)
        task.title = try validateTitle(title)
        task.description = description.trimmingCharacters(in: .whitespacesAndNewlines)
        repository.update(task)
        return task
    }

    public mutating func toggleCompleted(_ id: Int) throws -> Task {
        var task = try getTask(id)
        task.isCompleted.toggle()
        repository.update(task)
        return task
    }

    public mutating func deleteTask(_ id: Int) throws {
        _ = try getTask(id)
        repository.delete(id)
    }

    private func validateTitle(_ title: String) throws -> String {
        let trimmedTitle = title.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmedTitle.isEmpty else { throw TaskError.emptyTitle }
        return trimmedTitle
    }
}
