defmodule @MODULE@.Models.TaskItem do
  @moduledoc "Tarefa e seu estado de conclusão."

  @enforce_keys [:id, :title, :description]
  defstruct [:id, :title, :description, completed: false]

  @type t :: %__MODULE__{
          id: pos_integer(),
          title: String.t(),
          description: String.t(),
          completed: boolean()
        }
end
