import '../models/task.dart';
import 'task_repository.dart';

class InMemoryTaskRepository implements TaskRepository {
  final Map<int, Task> _tasks = {};
  var _nextId = 1;

  @override
  List<Task> getAll() => List.unmodifiable(_tasks.values);

  @override
  Task? findById(int id) => _tasks[id];

  @override
  Task add({required String title, required String description}) {
    final task = Task(id: _nextId++, title: title, description: description);
    _tasks[task.id] = task;
    return task;
  }

  @override
  void update(Task task) {
    if (!_tasks.containsKey(task.id)) {
      throw StateError('A tarefa ${task.id} não existe.');
    }
    _tasks[task.id] = task;
  }

  @override
  void delete(int id) {
    if (_tasks.remove(id) == null) {
      throw StateError('A tarefa $id não existe.');
    }
  }
}
