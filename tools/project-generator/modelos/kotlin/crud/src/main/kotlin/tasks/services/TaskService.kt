package tasks.services

import tasks.models.Task
import tasks.repositories.TaskRepository

class TaskNotFoundError(id: Int) : IllegalArgumentException("A tarefa $id não existe.")

class TaskService(private val repository: TaskRepository) {
    fun listTasks(): List<Task> = repository.getAll()

    fun getTask(id: Int): Task = repository.findById(id) ?: throw TaskNotFoundError(id)

    fun createTask(title: String, description: String): Task =
        repository.add(validateTitle(title), description.trim())

    fun updateTask(id: Int, title: String, description: String): Task =
        getTask(id).copy(title = validateTitle(title), description = description.trim())
            .also(repository::update)

    fun toggleCompleted(id: Int): Task {
        val current = getTask(id)
        return current.copy(isCompleted = !current.isCompleted).also(repository::update)
    }

    fun deleteTask(id: Int) {
        getTask(id)
        repository.delete(id)
    }

    private fun validateTitle(title: String): String =
        title.trim().also { require(it.isNotEmpty()) { "O título não pode ficar vazio." } }
}
