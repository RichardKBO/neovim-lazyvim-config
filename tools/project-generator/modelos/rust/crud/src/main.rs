use task_core::{
    controllers::TaskController, repositories::InMemoryTaskRepository, services::TaskService, views,
};

fn main() -> std::io::Result<()> {
    let service = TaskService::new(InMemoryTaskRepository::default());
    views::run(TaskController::new(service))
}
