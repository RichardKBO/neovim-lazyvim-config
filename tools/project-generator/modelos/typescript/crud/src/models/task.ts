export interface TaskChanges {
  title?: string;
  description?: string;
  isCompleted?: boolean;
}

export class Task {
  constructor(
    public readonly id: number,
    public readonly title: string,
    public readonly description: string,
    public readonly isCompleted = false,
  ) {}

  copyWith(changes: TaskChanges): Task {
    return new Task(
      this.id,
      changes.title ?? this.title,
      changes.description ?? this.description,
      changes.isCompleted ?? this.isCompleted,
    );
  }
}
