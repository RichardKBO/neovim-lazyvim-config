use crate::{
    models::Task,
    repositories::TaskRepository,
    services::{TaskError, TaskService},
};

pub struct TaskController<R> {
    service: TaskService<R>,
}

impl<R: TaskRepository> TaskController<R> {
    pub fn new(service: TaskService<R>) -> Self {
        Self { service }
    }

    pub fn list_tasks(&self) -> Vec<Task> {
        self.service.list_tasks()
    }

    pub fn get_task(&self, id: u64) -> Result<Task, TaskError> {
        self.service.get_task(id)
    }

    pub fn create_task(&mut self, title: &str, description: &str) -> Result<Task, TaskError> {
        self.service.create_task(title, description)
    }

    pub fn update_task(
        &mut self,
        id: u64,
        title: &str,
        description: &str,
    ) -> Result<Task, TaskError> {
        self.service.update_task(id, title, description)
    }

    pub fn toggle_completed(&mut self, id: u64) -> Result<Task, TaskError> {
        self.service.toggle_completed(id)
    }

    pub fn delete_task(&mut self, id: u64) -> Result<(), TaskError> {
        self.service.delete_task(id)
    }
}
