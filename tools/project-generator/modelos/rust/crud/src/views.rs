use crate::{controllers::TaskController, models::Task, repositories::TaskRepository};
use std::io::{self, Write};

const MENU: &str = "
  1. Listar tarefas
  2. Criar tarefa
  3. Editar tarefa
  4. Alternar conclusão
  5. Excluir tarefa
  6. Consultar por ID
  0. Sair
";

pub fn run<R: TaskRepository>(mut controller: TaskController<R>) -> io::Result<()> {
    println!("CRUD de tarefas em memória");
    loop {
        println!("{MENU}");
        match handle_option(&mut controller) {
            Ok(true) => {}
            Ok(false) => break,
            Err(error) if error.kind() == io::ErrorKind::UnexpectedEof => break,
            Err(error) if error.kind() == io::ErrorKind::InvalidInput => println!("Erro: {error}"),
            Err(error) => return Err(error),
        }
    }
    println!("Até logo!");
    Ok(())
}

fn handle_option<R: TaskRepository>(controller: &mut TaskController<R>) -> io::Result<bool> {
    match read_input("Escolha uma opção: ")?.as_str() {
        "0" => return Ok(false),
        "1" => {
            let tasks = controller.list_tasks();
            if tasks.is_empty() {
                println!("Nenhuma tarefa cadastrada.");
            }
            tasks.iter().for_each(print_task);
        }
        "2" => print_task(
            &controller
                .create_task(
                    &read_input("Título: ")?,
                    &read_input("Descrição (opcional): ")?,
                )
                .map_err(invalid_input)?,
        ),
        "3" => {
            let id = read_id()?;
            print_task(&controller.get_task(id).map_err(invalid_input)?);
            let task = controller
                .update_task(
                    id,
                    &read_input("Novo título: ")?,
                    &read_input("Nova descrição: ")?,
                )
                .map_err(invalid_input)?;
            print_task(&task);
        }
        "4" => print_task(
            &controller
                .toggle_completed(read_id()?)
                .map_err(invalid_input)?,
        ),
        "5" => {
            let id = read_id()?;
            if read_input(&format!("Excluir a tarefa {id}? (s/N): "))?.eq_ignore_ascii_case("s") {
                controller.delete_task(id).map_err(invalid_input)?;
                println!("Tarefa {id} excluída.");
            } else {
                println!("Exclusão cancelada.");
            }
        }
        "6" => print_task(&controller.get_task(read_id()?).map_err(invalid_input)?),
        _ => println!("Opção inválida."),
    }
    Ok(true)
}

fn invalid_input(error: impl ToString) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidInput, error.to_string())
}

fn read_input(prompt: &str) -> io::Result<String> {
    print!("{prompt}");
    io::stdout().flush()?;
    let mut line = String::new();
    if io::stdin().read_line(&mut line)? == 0 {
        return Err(io::ErrorKind::UnexpectedEof.into());
    }
    Ok(line.trim().into())
}

fn read_id() -> io::Result<u64> {
    read_input("ID da tarefa: ")?
        .parse::<u64>()
        .ok()
        .filter(|id| *id > 0)
        .ok_or_else(|| invalid_input("Digite um ID numérico positivo."))
}

fn print_task(task: &Task) {
    let status = if task.is_completed {
        "concluída"
    } else {
        "pendente"
    };
    println!("[{}] {} — {status}", task.id, task.title);
    let details = if task.description.is_empty() {
        "Sem descrição"
    } else {
        &task.description
    };
    println!("{details}");
}
