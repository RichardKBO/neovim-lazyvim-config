import type { Task } from "../models/task.js";

export interface TaskRepository {
  getAll(): Task[];
  findById(id: number): Task | undefined;
  add(title: string, description: string): Task;
  update(task: Task): void;
  delete(id: number): void;
}
