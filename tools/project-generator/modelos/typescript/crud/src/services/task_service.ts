import { Task } from "../models/task.js";
import type { TaskRepository } from "../repositories/task_repository.js";

export interface TaskUseCases {
  listTasks(): Task[];
  getTask(id: number): Task;
  createTask(title: string, description: string): Task;
  updateTask(id: number, title: string, description: string): Task;
  toggleCompleted(id: number): Task;
  deleteTask(id: number): void;
}

export class TaskValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "TaskValidationError";
  }
}

export class TaskNotFoundError extends Error {
  constructor(id: number) {
    super(`A tarefa ${id} não existe.`);
    this.name = "TaskNotFoundError";
  }
}

export class TaskService implements TaskUseCases {
  constructor(private readonly repository: TaskRepository) {}

  listTasks(): Task[] {
    return this.repository.getAll();
  }

  createTask(title: string, description: string): Task {
    const cleanTitle = this.validateTitle(title);
    return this.repository.add(cleanTitle, description.trim());
  }

  updateTask(id: number, title: string, description: string): Task {
    const currentTask = this.getTask(id);
    const updatedTask = currentTask.copyWith({
      title: this.validateTitle(title),
      description: description.trim(),
    });
    this.repository.update(updatedTask);
    return updatedTask;
  }

  toggleCompleted(id: number): Task {
    const task = this.getTask(id);
    const updatedTask = task.copyWith({ isCompleted: !task.isCompleted });
    this.repository.update(updatedTask);
    return updatedTask;
  }

  deleteTask(id: number): void {
    this.getTask(id);
    this.repository.delete(id);
  }

  private validateTitle(title: string): string {
    const cleanTitle = title.trim();
    if (cleanTitle.length === 0) {
      throw new TaskValidationError("O título não pode ficar vazio.");
    }
    return cleanTitle;
  }

  getTask(id: number): Task {
    const task = this.repository.findById(id);
    if (task === undefined) {
      throw new TaskNotFoundError(id);
    }
    return task;
  }
}
