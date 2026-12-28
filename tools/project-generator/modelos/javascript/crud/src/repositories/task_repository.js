/** @typedef {import("../models/task.js").Task} Task */

/**
 * Contract for task storage.
 * @typedef {object} TaskRepository
 * @property {() => Task[]} getAll
 * @property {(id: number) => Task | undefined} findById
 * @property {(title: string, description: string) => Task} add
 * @property {(task: Task) => void} update
 * @property {(id: number) => void} delete
 */

export {};
