import { Task } from "../models/task.js";
import type { TaskRepository } from "./task_repository.js";

export class InMemoryTaskRepository implements TaskRepository {
  private readonly tasks = new Map<number, Task>();
  private nextId = 1;

  getAll(): Task[] {
    return [...this.tasks.values()];
  }

  findById(id: number): Task | undefined {
    return this.tasks.get(id);
  }

  add(title: string, description: string): Task {
    const task = new Task(this.nextId, title, description);
    this.tasks.set(task.id, task);
    this.nextId += 1;
    return task;
  }

  update(task: Task): void {
    this.tasks.set(task.id, task);
  }

  delete(id: number): void {
    this.tasks.delete(id);
  }
}
