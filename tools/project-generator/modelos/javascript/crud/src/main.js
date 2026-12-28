import { TaskController } from "./controllers/task_controller.js";
import { InMemoryTaskRepository } from "./repositories/in_memory_task_repository.js";
import { TaskService } from "./services/task_service.js";
import { ConsoleView } from "./views/console_view.js";

const repository = new InMemoryTaskRepository();
const service = new TaskService(repository);
const controller = new TaskController(service);
const view = new ConsoleView(controller);

await view.run();
