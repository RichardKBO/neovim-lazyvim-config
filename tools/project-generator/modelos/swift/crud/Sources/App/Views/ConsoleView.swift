import Foundation
import TaskCore

struct ConsoleView {
    let controller: TaskController

    private enum InputError: Error { case endOfInput, invalidId }

    func run() {
        print("CRUD de tarefas em memória")
        menu: while true {
            print(
                """

                  1. Listar tarefas
                  2. Criar tarefa
                  3. Editar tarefa
                  4. Alternar conclusão
                  5. Excluir tarefa
                  6. Consultar por ID
                  0. Sair

                """)
            do {
                switch try read("Escolha uma opção: ") {
                case "0":
                    break menu
                case "1":
                    let tasks = controller.listTasks()
                    if tasks.isEmpty { print("Nenhuma tarefa cadastrada.") }
                    tasks.forEach(printTask)
                case "2":
                    try printTask(
                        controller.createTask(read("Título: "), read("Descrição (opcional): ")))
                case "3":
                    let id = try readId()
                    try printTask(controller.getTask(id))
                    try printTask(
                        controller.updateTask(id, read("Novo título: "), read("Nova descrição: ")))
                case "4":
                    try printTask(controller.toggleCompleted(readId()))
                case "5":
                    let id = try readId()
                    if try read("Excluir a tarefa \(id)? (s/N): ").lowercased() == "s" {
                        try controller.deleteTask(id)
                        print("Tarefa \(id) excluída.")
                    } else {
                        print("Exclusão cancelada.")
                    }
                case "6":
                    try printTask(controller.getTask(readId()))
                default:
                    print("Opção inválida.")
                }
            } catch InputError.endOfInput {
                break menu
            } catch InputError.invalidId {
                print("Erro: digite um ID numérico positivo.")
            } catch {
                print("Erro: \(error)")
            }
        }
        print("Até logo!")
    }

    private func read(_ prompt: String) throws -> String {
        print(prompt, terminator: "")
        guard let line = readLine() else { throw InputError.endOfInput }
        return line.trimmingCharacters(in: .whitespacesAndNewlines)
    }

    private func readId() throws -> Int {
        guard let id = Int(try read("ID da tarefa: ")), id > 0 else {
            throw InputError.invalidId
        }
        return id
    }

    private func printTask(_ task: Task) {
        let status = task.isCompleted ? "concluída" : "pendente"
        print("[\(task.id)] \(task.title) — \(status)")
        print(task.description.isEmpty ? "Sem descrição" : task.description)
    }
}
