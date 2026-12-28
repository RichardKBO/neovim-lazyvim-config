import 'dart:io';

import '../controllers/task_controller.dart';
import '../models/task.dart';

class ConsoleView {
  const ConsoleView(this._controller);

  final TaskController _controller;

  void run() {
    print('CRUD de tarefas — MVC + SOLID');
    print('Os dados existem somente enquanto este programa estiver aberto.');

    while (true) {
      _showMenu();
      final option = _read('Escolha uma opção: ');
      if (option == null || option == '0') {
        print('\nAté logo!');
        return;
      }

      try {
        switch (option) {
          case '1':
            _listTasks();
            break;
          case '2':
            _createTask();
            break;
          case '3':
            _updateTask();
            break;
          case '4':
            _toggleCompleted();
            break;
          case '5':
            _deleteTask();
            break;
          case '6':
            _printTask(_controller.getTask(_readId()));
            break;
          default:
            print('\nOpção inválida. Escolha de 0 a 6.');
        }
      } on ArgumentError catch (error) {
        print('\nErro: ${error.message}');
      } on StateError catch (error) {
        print('\nErro: ${error.message}');
      }
    }
  }

  void _showMenu() {
    print('''

  1. Listar tarefas
  2. Criar tarefa
  3. Editar tarefa
  4. Alternar conclusão
  5. Excluir tarefa
  6. Consultar por ID
  0. Sair
''');
  }

  void _listTasks() {
    final tasks = _controller.listTasks();
    if (tasks.isEmpty) {
      print('\nNenhuma tarefa cadastrada.');
      return;
    }

    print('\nTarefas:');
    for (final task in tasks) {
      _printTask(task);
    }
  }

  void _createTask() {
    final title = _readRequired('Título: ');
    final description = _read('Descrição (opcional): ');
    if (description == null) return;
    final task = _controller.createTask(title: title, description: description);
    print('\nTarefa ${task.id} criada.');
  }

  void _updateTask() {
    final id = _readId();
    final task = _controller.getTask(id);
    print('\nAtual: ${task.title} — ${task.description}');
    final title = _readRequired('Novo título: ');
    final description = _read('Nova descrição (opcional): ');
    if (description == null) return;
    _controller.updateTask(id: id, title: title, description: description);
    print('\nTarefa $id atualizada.');
  }

  void _toggleCompleted() {
    final id = _readId();
    _controller.toggleCompleted(id);
    print('\nStatus da tarefa $id atualizado.');
  }

  void _deleteTask() {
    final id = _readId();
    final confirmation = _read('Excluir a tarefa $id? (s/N): ');
    if (confirmation?.toLowerCase() != 's') {
      print('\nExclusão cancelada.');
      return;
    }

    _controller.deleteTask(id);
    print('\nTarefa $id excluída.');
  }

  int _readId() {
    final value = _readRequired('ID da tarefa: ');
    final id = int.tryParse(value);
    if (id == null || id <= 0) {
      throw ArgumentError.value(value, 'id', 'Digite um ID numérico positivo.');
    }
    return id;
  }

  String _readRequired(String prompt) {
    final value = _read(prompt)?.trim();
    if (value == null || value.isEmpty) {
      throw ArgumentError.value(value, 'input', 'Este campo é obrigatório.');
    }
    return value;
  }

  String? _read(String prompt) {
    stdout.write(prompt);
    return stdin.readLineSync();
  }

  void _printTask(Task task) {
    final status = task.isCompleted ? 'concluída' : 'pendente';
    print('\n[${task.id}] ${task.title} — $status');
    print(
      '    ${task.description.isEmpty ? 'Sem descrição' : task.description}',
    );
  }
}
