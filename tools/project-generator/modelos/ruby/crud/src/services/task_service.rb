# frozen_string_literal: true

require_relative "../models/task"

module TaskCrud
  class TaskValidationError < StandardError; end

  class TaskNotFoundError < StandardError
    def initialize(id)
      super("A tarefa #{id} não existe.")
    end
  end

  class TaskService
    def initialize(repository)
      @repository = repository
    end

    def list_tasks
      @repository.all
    end

    def get_task(id)
      @repository.find_by_id(id) || raise(TaskNotFoundError, id)
    end

    def create_task(title, description)
      @repository.add(validate_title(title), description.strip)
    end

    def update_task(id, title, description)
      task = get_task(id)
      updated_task = task.with(
        title: validate_title(title),
        description: description.strip
      )
      @repository.update(updated_task)
      updated_task
    end

    def toggle_completed(id)
      task = get_task(id)
      updated_task = task.with(is_completed: !task.is_completed)
      @repository.update(updated_task)
      updated_task
    end

    def delete_task(id)
      get_task(id)
      @repository.delete(id)
    end

    private

    def validate_title(title)
      clean_title = title.strip
      raise TaskValidationError, "O título não pode ficar vazio." if clean_title.empty?

      clean_title
    end
  end
end
