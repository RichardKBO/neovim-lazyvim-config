import '../models/task.dart';
import '../repositories/task_repository.dart';

class TaskService {
  const TaskService(this._repository);

  final TaskRepository _repository;

  List<Task> listTasks() => _repository.getAll();

  Task createTask({required String title, required String description}) {
    final cleanTitle = title.trim();
    if (cleanTitle.isEmpty) {
      throw ArgumentError.value(
        title,
        'title',
        'O título não pode ficar vazio.',
      );
    }

    return _repository.add(title: cleanTitle, description: description.trim());
  }

  Task updateTask({
    required int id,
    required String title,
    required String description,
  }) {
    final currentTask = getTask(id);
    final cleanTitle = title.trim();
    if (cleanTitle.isEmpty) {
      throw ArgumentError.value(
        title,
        'title',
        'O título não pode ficar vazio.',
      );
    }

    final updatedTask = currentTask.copyWith(
      title: cleanTitle,
      description: description.trim(),
    );
    _repository.update(updatedTask);
    return updatedTask;
  }

  void toggleCompleted(int id) {
    final task = getTask(id);
    _repository.update(task.copyWith(isCompleted: !task.isCompleted));
  }

  void deleteTask(int id) {
    getTask(id);
    _repository.delete(id);
  }

  Task getTask(int id) {
    final task = _repository.findById(id);
    if (task == null) {
      throw StateError('A tarefa $id não existe.');
    }
    return task;
  }
}
