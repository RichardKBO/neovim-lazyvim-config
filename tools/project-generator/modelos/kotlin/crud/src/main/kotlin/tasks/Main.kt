package tasks

import tasks.controllers.TaskController
import tasks.repositories.InMemoryTaskRepository
import tasks.services.TaskService
import tasks.views.ConsoleView

fun main() {
    ConsoleView(TaskController(TaskService(InMemoryTaskRepository()))).run()
}
