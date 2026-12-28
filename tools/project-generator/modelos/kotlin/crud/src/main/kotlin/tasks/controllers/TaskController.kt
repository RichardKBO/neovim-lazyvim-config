package tasks.controllers

import tasks.services.TaskService

class TaskController(private val service: TaskService) {
    fun listTasks() = service.listTasks()
    fun getTask(id: Int) = service.getTask(id)
    fun createTask(title: String, description: String) = service.createTask(title, description)
    fun updateTask(id: Int, title: String, description: String) = service.updateTask(id, title, description)
    fun toggleCompleted(id: Int) = service.toggleCompleted(id)
    fun deleteTask(id: Int) = service.deleteTask(id)
}
