export class Task {
  /**
   * @param {number} id
   * @param {string} title
   * @param {string} description
   * @param {boolean} [isCompleted]
   */
  constructor(id, title, description, isCompleted = false) {
    this.id = id;
    this.title = title;
    this.description = description;
    this.isCompleted = isCompleted;
    Object.freeze(this);
  }

  /**
   * @param {{title?: string, description?: string, isCompleted?: boolean}} changes
   * @returns {Task}
   */
  copyWith(changes) {
    return new Task(
      this.id,
      changes.title ?? this.title,
      changes.description ?? this.description,
      changes.isCompleted ?? this.isCompleted,
    );
  }
}
