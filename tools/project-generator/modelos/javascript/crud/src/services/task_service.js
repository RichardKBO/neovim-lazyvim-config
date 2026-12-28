/** @typedef {import("../models/task.js").Task} Task */
/** @typedef {import("../repositories/task_repository.js").TaskRepository} TaskRepository */

/**
 * @typedef {object} TaskUseCases
 * @property {() => Task[]} listTasks
 * @property {(id: number) => Task} getTask
 * @property {(title: string, description: string) => Task} createTask
 * @property {(id: number, title: string, description: string) => Task} updateTask
 * @property {(id: number) => Task} toggleCompleted
 * @property {(id: number) => void} deleteTask
 */

export class TaskValidationError extends Error {
  /** @param {string} message */
  constructor(message) {
    super(message);
    this.name = "TaskValidationError";
  }
}

export class TaskNotFoundError extends Error {
  /** @param {number} id */
  constructor(id) {
    super(`A tarefa ${id} não existe.`);
    this.name = "TaskNotFoundError";
  }
}

/** @implements {TaskUseCases} */
export class TaskService {
  /** @type {TaskRepository} */
  #repository;

  /** @param {TaskRepository} repository */
  constructor(repository) {
    this.#repository = repository;
  }

  /** @returns {Task[]} */
  listTasks() {
    return this.#repository.getAll();
  }

  /** @param {string} title @param {string} description @returns {Task} */
  createTask(title, description) {
    return this.#repository.add(this.validateTitle(title), description.trim());
  }

  /** @param {number} id @param {string} title @param {string} description @returns {Task} */
  updateTask(id, title, description) {
    const currentTask = this.getTask(id);
    const updatedTask = currentTask.copyWith({
      title: this.validateTitle(title),
      description: description.trim(),
    });
    this.#repository.update(updatedTask);
    return updatedTask;
  }

  /** @param {number} id @returns {Task} */
  toggleCompleted(id) {
    const task = this.getTask(id);
    const updatedTask = task.copyWith({ isCompleted: !task.isCompleted });
    this.#repository.update(updatedTask);
    return updatedTask;
  }

  /** @param {number} id */
  deleteTask(id) {
    this.getTask(id);
    this.#repository.delete(id);
  }

  /** @param {string} title @returns {string} */
  validateTitle(title) {
    const cleanTitle = title.trim();
    if (cleanTitle.length === 0) {
      throw new TaskValidationError("O título não pode ficar vazio.");
    }
    return cleanTitle;
  }

  /** @param {number} id @returns {Task} */
  getTask(id) {
    const task = this.#repository.findById(id);
    if (task === undefined) {
      throw new TaskNotFoundError(id);
    }
    return task;
  }
}
