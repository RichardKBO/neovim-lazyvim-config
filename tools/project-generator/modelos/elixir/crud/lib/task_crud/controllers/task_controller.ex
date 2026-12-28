defmodule @MODULE@.Controllers.TaskController do
  @moduledoc "Expõe os casos de uso para a interface de terminal."

  alias @MODULE@.Services.TaskService

  defdelegate create_task(service, title, description), to: TaskService
  defdelegate list_tasks(service), to: TaskService
  defdelegate get_task(service, id), to: TaskService
  defdelegate update_task(service, id, title, description), to: TaskService
  defdelegate toggle_completed(service, id), to: TaskService
  defdelegate delete_task(service, id), to: TaskService
end
