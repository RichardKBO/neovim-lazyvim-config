import { createInterface } from "node:readline";
import { stdin, stdout } from "node:process";
import {
  TaskNotFoundError,
  TaskValidationError,
} from "../services/task_service.js";

/** @typedef {{question: (prompt: string) => Promise<string>}} Terminal */
/** @typedef {import("../models/task.js").Task} Task */
/** @typedef {import("../controllers/task_controller.js").TaskController} TaskController */

class InputEnded extends Error {}

export class ConsoleView {
  /** @type {TaskController} */
  #controller;

  /** @param {TaskController} controller */
  constructor(controller) {
    this.#controller = controller;
  }

  async run() {
    const input = createInterface({ input: stdin, crlfDelay: Infinity });
    const lines = input[Symbol.asyncIterator]();
    /** @type {Terminal} */
    const terminal = {
      async question(prompt) {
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

  /** @param {Terminal} terminal */
  async runMenu(terminal) {
    while (true) {
      this.showMenu();
      const option = (await terminal.question("Escolha uma opção: ")).trim();
      if (option === "0") {
        console.log("\nAté logo!");
        return;
      }

      try {
        await this.handleOption(option, terminal);
      } catch (error) {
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

  /** @param {string} option @param {Terminal} terminal */
  async handleOption(option, terminal) {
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
        this.printTask(this.#controller.getTask(await this.readId(terminal)));
        return;
      default:
        console.log("\nOpção inválida. Escolha de 0 a 6.");
    }
  }

  showMenu() {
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

  listTasks() {
    const tasks = this.#controller.listTasks();
    if (tasks.length === 0) {
      console.log("\nNenhuma tarefa cadastrada.");
      return;
    }

    console.log("\nTarefas:");
    tasks.forEach((task) => this.printTask(task));
  }

  /** @param {Terminal} terminal */
  async createTask(terminal) {
    const title = await this.readRequired(terminal, "Título: ");
    const description = await terminal.question("Descrição (opcional): ");
    const task = this.#controller.createTask(title, description);
    console.log(`\nTarefa ${task.id} criada.`);
  }

  /** @param {Terminal} terminal */
  async updateTask(terminal) {
    const id = await this.readId(terminal);
    const task = this.#controller.getTask(id);

    console.log(`\nAtual: ${task.title} — ${task.description}`);
    const title = await this.readRequired(terminal, "Novo título: ");
    const description = await terminal.question("Nova descrição (opcional): ");
    this.#controller.updateTask(id, title, description);
    console.log(`\nTarefa ${id} atualizada.`);
  }

  /** @param {number} id */
  toggleCompleted(id) {
    this.#controller.toggleCompleted(id);
    console.log(`\nStatus da tarefa ${id} atualizado.`);
  }

  /** @param {Terminal} terminal */
  async deleteTask(terminal) {
    const id = await this.readId(terminal);
    const confirmation = await terminal.question(
      `Excluir a tarefa ${id}? (s/N): `,
    );
    if (confirmation.trim().toLowerCase() !== "s") {
      console.log("\nExclusão cancelada.");
      return;
    }

    this.#controller.deleteTask(id);
    console.log(`\nTarefa ${id} excluída.`);
  }

  /** @param {Terminal} terminal @returns {Promise<number>} */
  async readId(terminal) {
    const value = await this.readRequired(terminal, "ID da tarefa: ");
    const id = Number(value);
    if (!Number.isSafeInteger(id) || id <= 0) {
      throw new TaskValidationError("Digite um ID numérico positivo.");
    }
    return id;
  }

  /** @param {Terminal} terminal @param {string} prompt @returns {Promise<string>} */
  async readRequired(terminal, prompt) {
    const value = (await terminal.question(prompt)).trim();
    if (value.length === 0) {
      throw new TaskValidationError("Este campo é obrigatório.");
    }
    return value;
  }

  /** @param {Task} task */
  printTask(task) {
    const status = task.isCompleted ? "concluída" : "pendente";
    console.log(`\n[${task.id}] ${task.title} — ${status}`);
    console.log(
      `    ${task.description.length === 0 ? "Sem descrição" : task.description}`,
    );
  }
}
