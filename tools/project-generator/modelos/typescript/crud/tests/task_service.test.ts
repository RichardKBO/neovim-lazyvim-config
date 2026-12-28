import { test } from "node:test";
import * as assert from "node:assert/strict";
import { InMemoryTaskRepository } from "../src/repositories/in_memory_task_repository.js";
import {
  TaskService,
  TaskValidationError,
  TaskNotFoundError,
} from "../src/services/task_service.js";

test("create trims input and lists the task", () => {
  const service = new TaskService(new InMemoryTaskRepository());
  const task = service.createTask("  Estudar  ", "  TypeScript  ");
  assert.equal(task.title, "Estudar");
  assert.equal(task.description, "TypeScript");
  assert.deepEqual(service.listTasks(), [task]);
});

test("blank titles do not mutate the repository", () => {
  const service = new TaskService(new InMemoryTaskRepository());
  assert.throws(() => service.createTask(" \t ", ""), TaskValidationError);
  assert.deepEqual(service.listTasks(), []);
});

test("update, complete and delete", () => {
  const service = new TaskService(new InMemoryTaskRepository());
  const task = service.createTask("Original", "");
  assert.equal(service.updateTask(task.id, " Novo ", " Texto ").title, "Novo");
  assert.equal(service.toggleCompleted(task.id).isCompleted, true);
  service.deleteTask(task.id);
  assert.deepEqual(service.listTasks(), []);
  assert.throws(() => service.deleteTask(task.id), TaskNotFoundError);
});
