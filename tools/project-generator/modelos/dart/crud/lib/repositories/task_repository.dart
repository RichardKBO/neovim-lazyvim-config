import '../models/task.dart';

abstract interface class TaskRepository {
  List<Task> getAll();
  Task? findById(int id);
  Task add({required String title, required String description});
  void update(Task task);
  void delete(int id);
}
