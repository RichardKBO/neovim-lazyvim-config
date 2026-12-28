package tasks.views

import tasks.controllers.TaskController
import tasks.models.Task

class ConsoleView(private val controller: TaskController) {
    private class InputEnded : RuntimeException()

    fun run() {
        println("CRUD de tarefas em memória")
        while (true) {
            try {
                println(
                    """
                    |
                    |  1. Listar tarefas
                    |  2. Criar tarefa
                    |  3. Editar tarefa
                    |  4. Alternar conclusão
                    |  5. Excluir tarefa
                    |  6. Consultar por ID
                    |  0. Sair
                    |
                    """.trimMargin()
                )
                when (readInput("Escolha uma opção: ")) {
                    "0" -> break
                    "1" -> {
                        val tasks = controller.listTasks()
                        if (tasks.isEmpty()) println("Nenhuma tarefa cadastrada.")
                        tasks.forEach(::printTask)
                    }
                    "2" -> printTask(controller.createTask(readInput("Título: "), readInput("Descrição (opcional): ")))
                    "3" -> {
                        val id = readId()
                        printTask(controller.getTask(id))
                        printTask(controller.updateTask(id, readInput("Novo título: "), readInput("Nova descrição (opcional): ")))
                    }
                    "4" -> printTask(controller.toggleCompleted(readId()))
                    "5" -> {
                        val id = readId()
                        if (readInput("Excluir a tarefa $id? (s/N): ").equals("s", ignoreCase = true)) {
                            controller.deleteTask(id)
                            println("Tarefa $id excluída.")
                        } else {
                            println("Exclusão cancelada.")
                        }
                    }
                    "6" -> printTask(controller.getTask(readId()))
                    else -> println("Opção inválida.")
                }
            } catch (_: InputEnded) {
                break
            } catch (error: IllegalArgumentException) {
                println("Erro: ${error.message}")
            }
        }
        println("Até logo!")
    }

    private fun readInput(prompt: String): String {
        print(prompt)
        return readlnOrNull()?.trim() ?: throw InputEnded()
    }

    private fun readId(): Int = readInput("ID da tarefa: ").toIntOrNull()?.takeIf { it > 0 }
        ?: throw IllegalArgumentException("Digite um ID numérico positivo.")

    private fun printTask(task: Task) {
        val status = if (task.isCompleted) "concluída" else "pendente"
        println("[${task.id}] ${task.title} — $status")
        println(task.description.ifEmpty { "Sem descrição" })
    }
}
