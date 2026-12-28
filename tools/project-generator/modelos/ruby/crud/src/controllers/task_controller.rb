# frozen_string_literal: true

module TaskCrud
  class TaskController
    def initialize(service)
      @service = service
    end

    def list_tasks
      @service.list_tasks
    end

    def get_task(id)
      @service.get_task(id)
    end

    def create_task(title, description)
      @service.create_task(title, description)
    end

    def update_task(id, title, description)
      @service.update_task(id, title, description)
    end

    def toggle_completed(id)
      @service.toggle_completed(id)
    end

    def delete_task(id)
      @service.delete_task(id)
    end
  end
end
