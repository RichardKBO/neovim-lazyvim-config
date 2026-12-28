class Task {
  const Task({
    required this.id,
    required this.title,
    required this.description,
    this.isCompleted = false,
  });

  final int id;
  final String title;
  final String description;
  final bool isCompleted;

  Task copyWith({String? title, String? description, bool? isCompleted}) {
    return Task(
      id: id,
      title: title ?? this.title,
      description: description ?? this.description,
      isCompleted: isCompleted ?? this.isCompleted,
    );
  }
}
