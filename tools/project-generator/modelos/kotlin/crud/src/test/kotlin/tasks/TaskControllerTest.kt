package tasks

import tasks.controllers.TaskController
import tasks.repositories.InMemoryTaskRepository
import tasks.services.TaskService
import tasks.services.TaskNotFoundError
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class TaskControllerTest {
    private val crud = TaskController(TaskService(InMemoryTaskRepository()))

    @Test
    fun taskLifecycle() {
        val task = crud.createTask("  Ler ", " notas ")
        assertEquals("Ler", task.title)
        assertEquals("notas", task.description)
        assertEquals(listOf(task), crud.listTasks())
        assertEquals(task, crud.getTask(task.id))
        assertEquals("Revisar", crud.updateTask(task.id, " Revisar ", "").title)
        assertTrue(crud.toggleCompleted(task.id).isCompleted)
        assertFalse(crud.toggleCompleted(task.id).isCompleted)
        crud.deleteTask(task.id)
        assertTrue(crud.listTasks().isEmpty())
        assertTrue(crud.createTask("Próxima", "").id > task.id)
    }

    @Test
    fun invalidInputPreservesState() {
        val task = crud.createTask("Original", "")
        assertFailsWith<IllegalArgumentException> { crud.updateTask(task.id, " ", "") }
        assertFailsWith<TaskNotFoundError> { crud.deleteTask(999) }
        assertEquals(listOf(task), crud.listTasks())
    }
}
