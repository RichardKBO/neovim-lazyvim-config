use task_core::{
    controllers::TaskController,
    repositories::InMemoryTaskRepository,
    services::{TaskError, TaskService},
};

#[test]
fn task_lifecycle() {
    let mut crud = TaskController::new(TaskService::new(InMemoryTaskRepository::default()));
    let task = crud.create_task("  Ler ", " notas ").unwrap();
    assert_eq!(task.title, "Ler");
    assert_eq!(task.description, "notas");
    assert_eq!(crud.list_tasks(), vec![task.clone()]);
    assert_eq!(crud.get_task(task.id).unwrap(), task);
    assert_eq!(
        crud.update_task(task.id, " Revisar ", "").unwrap().title,
        "Revisar"
    );
    assert!(crud.toggle_completed(task.id).unwrap().is_completed);
    assert!(!crud.toggle_completed(task.id).unwrap().is_completed);
    crud.delete_task(task.id).unwrap();
    assert!(crud.list_tasks().is_empty());
    assert!(crud.create_task("Próxima", "").unwrap().id > task.id);
}

#[test]
fn invalid_input_preserves_state() {
    let mut crud = TaskController::new(TaskService::new(InMemoryTaskRepository::default()));
    let task = crud.create_task("Original", "").unwrap();
    assert_eq!(
        crud.update_task(task.id, " ", ""),
        Err(TaskError::EmptyTitle)
    );
    assert_eq!(crud.delete_task(999), Err(TaskError::TaskNotFound(999)));
    assert_eq!(crud.list_tasks(), vec![task]);
}
