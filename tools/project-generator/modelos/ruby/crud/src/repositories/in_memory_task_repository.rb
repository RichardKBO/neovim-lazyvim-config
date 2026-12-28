# frozen_string_literal: true

require_relative "task_repository"
require_relative "../models/task"

module TaskCrud
  class InMemoryTaskRepository < TaskRepository
    def initialize
      super
      @tasks = {}
      @next_id = 1
    end

    def all
      @tasks.values.sort_by(&:id)
    end

    def find_by_id(id)
      @tasks[id]
    end

    def add(title, description)
      task = Task.new(id: @next_id, title: title, description: description)
      @tasks[task.id] = task
      @next_id += 1
      task
    end

    def update(task)
      @tasks[task.id] = task
    end

    def delete(id)
      @tasks.delete(id)
    end
  end
end
