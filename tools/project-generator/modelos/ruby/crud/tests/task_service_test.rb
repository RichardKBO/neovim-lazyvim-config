# frozen_string_literal: true

require "minitest/autorun"
require_relative "../src/repositories/in_memory_task_repository"
require_relative "../src/services/task_service"

class TaskServiceTest < Minitest::Test
  def setup
    @service = TaskCrud::TaskService.new(TaskCrud::InMemoryTaskRepository.new)
  end

  def test_create_trims_and_lists
    task = @service.create_task("  Estudar  ", "  Ruby  ")
    assert_equal "Estudar", task.title
    assert_equal "Ruby", task.description
    assert_equal [task], @service.list_tasks
  end

  def test_validation_does_not_mutate
    assert_raises(TaskCrud::TaskValidationError) { @service.create_task(" \t ", "") }
    assert_empty @service.list_tasks
  end

  def test_find_by_id
    task = @service.create_task("Estudar", "")
    assert_same task, @service.get_task(task.id)
    assert_raises(TaskCrud::TaskNotFoundError) { @service.get_task(task.id + 1) }
  end

  def test_update_complete_and_delete
    task = @service.create_task("Original", "")
    assert_equal "Novo", @service.update_task(task.id, " Novo ", " Texto ").title
    assert @service.toggle_completed(task.id).is_completed
    @service.delete_task(task.id)
    assert_empty @service.list_tasks
    assert_raises(TaskCrud::TaskNotFoundError) { @service.delete_task(task.id) }
  end
end
