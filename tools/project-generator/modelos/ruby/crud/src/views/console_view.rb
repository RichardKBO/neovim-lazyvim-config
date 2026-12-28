# frozen_string_literal: true

require_relative "../services/task_service"

module TaskCrud
  class ConsoleView
    ACTIONS = {
      "1" => :list_tasks,
      "2" => :create_task,
      "3" => :update_task,
      "4" => :toggle_completed,
      "5" => :delete_task,
      "6" => :find_task
    }.freeze

    def initialize(controller, input: $stdin, output: $stdout)
      @controller = controller
      @input = input
      @output = output
    end

    def run
      @output.puts "CRUD de tarefas", "Os dados ficam em memória enquanto o programa estiver aberto."

      catch(:exit_console) { run_menu }
      @output.puts "\nAté logo!"
    end

    private

    def run_menu
      loop do
        show_menu
        option = read_line("Escolha uma opção: ")
        break if option == "0"

        handle_option(option)
      end
    end

    def handle_option(option)
      action = ACTIONS[option]
      return @output.puts "\nOpção inválida. Escolha de 0 a 6." unless action

      send(action)
    rescue TaskValidationError, TaskNotFoundError => e
      @output.puts "\nErro: #{e.message}"
    end

    def show_menu
      @output.puts "",
                   "  1. Listar tarefas",
                   "  2. Criar tarefa",
                   "  3. Editar tarefa",
                   "  4. Alternar conclusão",
                   "  5. Excluir tarefa",
                   "  6. Buscar tarefa por ID",
                   "  0. Sair",
                   ""
    end

    def list_tasks
      tasks = @controller.list_tasks
      return @output.puts "\nNenhuma tarefa cadastrada." if tasks.empty?

      @output.puts "\nTarefas:"
      tasks.each { |task| print_task(task) }
    end

    def find_task
      print_task(@controller.get_task(read_id))
    end

    def create_task
      task = @controller.create_task(read_line("Título: "), read_line("Descrição (opcional): "))
      @output.puts "\nTarefa #{task.id} criada."
    end

    def update_task
      id = read_id
      print_task(@controller.get_task(id))
      title = read_line("Novo título: ")
      description = read_line("Nova descrição (opcional): ")

      @controller.update_task(id, title, description)
      @output.puts "\nTarefa #{id} atualizada."
    end

    def toggle_completed
      task = @controller.toggle_completed(read_id)
      @output.puts "\nStatus da tarefa #{task.id} atualizado."
      print_task(task)
    end

    def delete_task
      id = read_id
      print_task(@controller.get_task(id))
      confirmation = read_line("Excluir a tarefa #{id}? (s/N): ")
      unless confirmation.casecmp?("s")
        @output.puts "\nExclusão cancelada."
        return
      end

      @controller.delete_task(id)
      @output.puts "\nTarefa #{id} excluída."
    end

    def read_id
      id = Integer(read_line("ID da tarefa: "), 10, exception: false)
      raise TaskValidationError, "Digite um ID numérico positivo." unless id&.positive?

      id
    end

    def read_line(prompt)
      @output.print prompt
      @output.flush
      line = @input.gets
      throw :exit_console if line.nil?

      line.strip
    end

    def print_task(task)
      status = task.is_completed ? "concluída" : "pendente"
      description = task.description.empty? ? "Sem descrição" : task.description
      @output.puts "\n[#{task.id}] #{task.title} — #{status}"
      @output.puts "    #{description}"
    end
  end
end
