import { Task } from "../models/task.js";

/** @typedef {import("./task_repository.js").TaskRepository} TaskRepository */
/** @typedef {import("../models/task.js").Task} TaskType */
/** @implements {TaskRepository} */
export class InMemoryTaskRepository {
  /** @type {Map<number, TaskType>} */
  #tasks = new Map();
  #nextId = 1;

  constructor() {}

  /** @returns {TaskType[]} */
  getAll() {
    return [...this.#tasks.values()];
  }

  /** @param {number} id @returns {TaskType | undefined} */
  findById(id) {
    return this.#tasks.get(id);
  }

  /** @param {string} title @param {string} description @returns {TaskType} */
  add(title, description) {
    const task = new Task(this.#nextId, title, description);
    this.#tasks.set(task.id, task);
    this.#nextId += 1;
    return task;
  }

  /** @param {TaskType} task */
  update(task) {
    this.#tasks.set(task.id, task);
  }

  /** @param {number} id */
  delete(id) {
    this.#tasks.delete(id);
  }
}
