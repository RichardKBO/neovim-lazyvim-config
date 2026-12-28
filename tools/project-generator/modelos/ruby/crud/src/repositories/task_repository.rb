# frozen_string_literal: true

module TaskCrud
  class TaskRepository
    def all
      raise NotImplementedError, "Implemente #all na classe concreta."
    end

    def find_by_id(_id)
      raise NotImplementedError, "Implemente #find_by_id na classe concreta."
    end

    def add(_title, _description)
      raise NotImplementedError, "Implemente #add na classe concreta."
    end

    def update(_task)
      raise NotImplementedError, "Implemente #update na classe concreta."
    end

    def delete(_id)
      raise NotImplementedError, "Implemente #delete na classe concreta."
    end
  end
end
