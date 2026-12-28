import type { Task } from "../models/task.js";
import type { TaskUseCases } from "../services/task_service.js";

export class TaskController {
  constructor(private readonly service: TaskUseCases) {}

  listTasks(): Task[] {
    return this.service.listTasks();
  }

  createTask(title: string, description: string): Task {
    return this.service.createTask(title, description);
  }

  updateTask(id: number, title: string, description: string): Task {
    return this.service.updateTask(id, title, description);
  }

  toggleCompleted(id: number): Task {
    return this.service.toggleCompleted(id);
  }

  deleteTask(id: number): void {
    this.service.deleteTask(id);
  }

  getTask(id: number): Task {
    return this.service.getTask(id);
  }
}
