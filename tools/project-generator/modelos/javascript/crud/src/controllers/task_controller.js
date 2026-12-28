/** @typedef {import("../models/task.js").Task} Task */
/** @typedef {import("../services/task_service.js").TaskUseCases} TaskUseCases */

export class TaskController {
  /** @type {TaskUseCases} */
  #service;

  /** @param {TaskUseCases} service */
  constructor(service) {
    this.#service = service;
  }

  /** @returns {Task[]} */
  listTasks() {
    return this.#service.listTasks();
  }

  /** @param {string} title @param {string} description @returns {Task} */
  createTask(title, description) {
    return this.#service.createTask(title, description);
  }

  /** @param {number} id @param {string} title @param {string} description @returns {Task} */
  updateTask(id, title, description) {
    return this.#service.updateTask(id, title, description);
  }

  /** @param {number} id @returns {Task} */
  toggleCompleted(id) {
    return this.#service.toggleCompleted(id);
  }

  /** @param {number} id */
  deleteTask(id) {
    this.#service.deleteTask(id);
  }

  /** @param {number} id */
  getTask(id) {
    return this.#service.getTask(id);
  }
}
