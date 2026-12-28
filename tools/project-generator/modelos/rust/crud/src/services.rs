use crate::{models::Task, repositories::TaskRepository};
use std::fmt;

#[derive(Debug, PartialEq, Eq)]
pub enum TaskError {
    EmptyTitle,
    TaskNotFound(u64),
}

impl fmt::Display for TaskError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::EmptyTitle => write!(f, "O título não pode ficar vazio."),
            Self::TaskNotFound(id) => write!(f, "A tarefa {id} não existe."),
        }
    }
}

impl std::error::Error for TaskError {}

pub struct TaskService<R> {
    repository: R,
}

impl<R: TaskRepository> TaskService<R> {
    pub fn new(repository: R) -> Self {
        Self { repository }
    }

    pub fn list_tasks(&self) -> Vec<Task> {
        self.repository.get_all()
    }

    pub fn get_task(&self, id: u64) -> Result<Task, TaskError> {
        self.repository
            .find_by_id(id)
            .ok_or(TaskError::TaskNotFound(id))
    }

    pub fn create_task(&mut self, title: &str, description: &str) -> Result<Task, TaskError> {
        let title = validate_title(title)?;
        Ok(self.repository.add(title, description.trim().into()))
    }

    pub fn update_task(
        &mut self,
        id: u64,
        title: &str,
        description: &str,
    ) -> Result<Task, TaskError> {
        let mut task = self.get_task(id)?;
        task.title = validate_title(title)?;
        task.description = description.trim().into();
        self.repository.update(task.clone());
        Ok(task)
    }

    pub fn toggle_completed(&mut self, id: u64) -> Result<Task, TaskError> {
        let mut task = self.get_task(id)?;
        task.is_completed = !task.is_completed;
        self.repository.update(task.clone());
        Ok(task)
    }

    pub fn delete_task(&mut self, id: u64) -> Result<(), TaskError> {
        self.get_task(id)?;
        self.repository.delete(id);
        Ok(())
    }
}

fn validate_title(title: &str) -> Result<String, TaskError> {
    let trimmed_title = title.trim();
    if trimmed_title.is_empty() {
        Err(TaskError::EmptyTitle)
    } else {
        Ok(trimmed_title.into())
    }
}
