import 'package:@PACOTE@/repositories/in_memory_task_repository.dart';
import 'package:@PACOTE@/services/task_service.dart';
import 'package:test/test.dart';

void main() {
  late TaskService service;
  setUp(() => service = TaskService(InMemoryTaskRepository()));

  test('create trims and lists', () {
    final task = service.createTask(
      title: '  Estudar  ',
      description: '  Dart  ',
    );
    expect(task.title, 'Estudar');
    expect(task.description, 'Dart');
    expect(service.listTasks(), [task]);
  });

  test('blank titles do not mutate', () {
    expect(
      () => service.createTask(title: ' \t ', description: ''),
      throwsArgumentError,
    );
    expect(service.listTasks(), isEmpty);
  });

  test('update, complete and delete', () {
    final task = service.createTask(title: 'Original', description: '');
    expect(
      service
          .updateTask(id: task.id, title: ' Novo ', description: ' Texto ')
          .title,
      'Novo',
    );
    service.toggleCompleted(task.id);
    expect(service.listTasks().single.isCompleted, isTrue);
    service.deleteTask(task.id);
    expect(service.listTasks(), isEmpty);
    expect(() => service.deleteTask(task.id), throwsStateError);
  });
}
