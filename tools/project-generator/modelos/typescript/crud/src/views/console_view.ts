import { createInterface } from "node:readline";
import { stdin, stdout } from "node:process";
import type { TaskController } from "../controllers/task_controller.js";
import type { Task } from "../models/task.js";
import {
  TaskNotFoundError,
  TaskValidationError,
} from "../services/task_service.js";

type Interface = { question(prompt: string): Promise<string> };

class InputEnded extends Error {}

export class ConsoleView {
  constructor(private readonly controller: TaskController) {}

  async run(): Promise<void> {
    const input = createInterface({ input: stdin, crlfDelay: Infinity });
    const lines = input[Symbol.asyncIterator]();
    const terminal = {
      async question(prompt: string) {
        stdout.write(prompt);
        const line = await lines.next();
        if (line.done) throw new InputEnded();
        return line.value;
      },
    };
    console.log("CRUD de tarefas — MVC + SOLID");
    console.log(
      "Os dados existem somente enquanto este programa estiver aberto.",
    );

    try {
      await this.runMenu(terminal);
    } catch (error) {
      if (!(error instanceof InputEnded)) throw error;
      console.log("\nAté logo!");
    } finally {
      input.close();
    }
  }

  private async runMenu(terminal: Interface): Promise<void> {
    while (true) {
      this.showMenu();
      const option = (await terminal.question("Escolha uma opção: ")).trim();
      if (option === "0") {
        console.log("\nAté logo!");
        return;
      }

      try {
        await this.handleOption(option, terminal);
      } catch (error: unknown) {
        if (
          error instanceof TaskValidationError ||
          error instanceof TaskNotFoundError
        ) {
          console.log(`\nErro: ${error.message}`);
        } else {
          throw error;
        }
      }
    }
  }

  private async handleOption(
    option: string,
    terminal: Interface,
  ): Promise<void> {
    switch (option) {
      case "1":
        this.listTasks();
        return;
      case "2":
        await this.createTask(terminal);
        return;
      case "3":
        await this.updateTask(terminal);
        return;
      case "4":
        this.toggleCompleted(await this.readId(terminal));
        return;
      case "5":
        await this.deleteTask(terminal);
        return;
      case "6":
        this.printTask(this.controller.getTask(await this.readId(terminal)));
        return;
      default:
        console.log("\nOpção inválida. Escolha de 0 a 6.");
    }
  }

  private showMenu(): void {
    console.log(
      [
        "",
        "  1. Listar tarefas",
        "  2. Criar tarefa",
        "  3. Editar tarefa",
        "  4. Alternar conclusão",
        "  5. Excluir tarefa",
        "  6. Consultar por ID",
        "  0. Sair",
        "",
      ].join("\n"),
    );
  }

  private listTasks(): void {
    const tasks = this.controller.listTasks();
    if (tasks.length === 0) {
      console.log("\nNenhuma tarefa cadastrada.");
      return;
    }

    console.log("\nTarefas:");
    tasks.forEach((task) => this.printTask(task));
  }

  private async createTask(terminal: Interface): Promise<void> {
    const title = await this.readRequired(terminal, "Título: ");
    const description = await terminal.question("Descrição (opcional): ");
    const task = this.controller.createTask(title, description);
    console.log(`\nTarefa ${task.id} criada.`);
  }

  private async updateTask(terminal: Interface): Promise<void> {
    const id = await this.readId(terminal);
    const task = this.controller.getTask(id);

    console.log(`\nAtual: ${task.title} — ${task.description}`);
    const title = await this.readRequired(terminal, "Novo título: ");
    const description = await terminal.question("Nova descrição (opcional): ");
    this.controller.updateTask(id, title, description);
    console.log(`\nTarefa ${id} atualizada.`);
  }

  private toggleCompleted(id: number): void {
    this.controller.toggleCompleted(id);
    console.log(`\nStatus da tarefa ${id} atualizado.`);
  }

  private async deleteTask(terminal: Interface): Promise<void> {
    const id = await this.readId(terminal);
    const confirmation = await terminal.question(
      `Excluir a tarefa ${id}? (s/N): `,
    );
    if (confirmation.trim().toLowerCase() !== "s") {
      console.log("\nExclusão cancelada.");
      return;
    }

    this.controller.deleteTask(id);
    console.log(`\nTarefa ${id} excluída.`);
  }

  private async readId(terminal: Interface): Promise<number> {
    const value = await this.readRequired(terminal, "ID da tarefa: ");
    const id = Number(value);
    if (!Number.isSafeInteger(id) || id <= 0) {
      throw new TaskValidationError("Digite um ID numérico positivo.");
    }
    return id;
  }

  private async readRequired(
    terminal: Interface,
    prompt: string,
  ): Promise<string> {
    const value = (await terminal.question(prompt)).trim();
    if (value.length === 0) {
      throw new TaskValidationError("Este campo é obrigatório.");
    }
    return value;
  }

  private printTask(task: Task): void {
    const status = task.isCompleted ? "concluída" : "pendente";
    console.log(`\n[${task.id}] ${task.title} — ${status}`);
    console.log(
      `    ${task.description.length === 0 ? "Sem descrição" : task.description}`,
    );
  }
}
