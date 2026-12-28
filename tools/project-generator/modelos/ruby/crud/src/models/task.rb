# frozen_string_literal: true

module TaskCrud
  class Task
    attr_reader :id, :title, :description, :is_completed

    def initialize(id:, title:, description:, is_completed: false)
      @id = id
      @title = title.dup.freeze
      @description = description.dup.freeze
      @is_completed = is_completed
      freeze
    end

    def with(title: @title, description: @description, is_completed: @is_completed)
      Task.new(
        id: id,
        title: title,
        description: description,
        is_completed: is_completed
      )
    end
  end
end
