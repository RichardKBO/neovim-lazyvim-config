package tasks.repositories

import tasks.models.Task

interface TaskRepository {
    fun getAll(): List<Task>
    fun findById(id: Int): Task?
    fun add(title: String, description: String): Task
    fun update(task: Task)
    fun delete(id: Int)
}

class InMemoryTaskRepository : TaskRepository {
    private val tasks = linkedMapOf<Int, Task>()
    private var nextId = 1

    override fun getAll(): List<Task> = tasks.values.toList()
    override fun findById(id: Int): Task? = tasks[id]

    override fun add(title: String, description: String): Task {
        val task = Task(nextId++, title, description)
        tasks[task.id] = task
        return task
    }

    override fun update(task: Task) {
        tasks[task.id] = task
    }

    override fun delete(id: Int) {
        tasks.remove(id)
    }
}
