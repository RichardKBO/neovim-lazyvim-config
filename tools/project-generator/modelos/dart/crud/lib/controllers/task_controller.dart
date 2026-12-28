import '../models/task.dart';
import '../services/task_service.dart';

class TaskController {
  const TaskController(this._service);

  final TaskService _service;

  Task getTask(int id) => _service.getTask(id);

  List<Task> listTasks() => _service.listTasks();

  Task createTask({required String title, required String description}) {
    return _service.createTask(title: title, description: description);
  }

  Task updateTask({
    required int id,
    required String title,
    required String description,
  }) {
    return _service.updateTask(id: id, title: title, description: description);
  }

  void toggleCompleted(int id) => _service.toggleCompleted(id);

  void deleteTask(int id) => _service.deleteTask(id);
}
