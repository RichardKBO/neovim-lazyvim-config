use crate::models::Task;
use std::collections::BTreeMap;

pub trait TaskRepository {
    fn get_all(&self) -> Vec<Task>;
    fn find_by_id(&self, id: u64) -> Option<Task>;
    fn add(&mut self, title: String, description: String) -> Task;
    fn update(&mut self, task: Task);
    fn delete(&mut self, id: u64);
}

#[derive(Default)]
pub struct InMemoryTaskRepository {
    tasks: BTreeMap<u64, Task>,
    last_id: u64,
}

impl TaskRepository for InMemoryTaskRepository {
    fn get_all(&self) -> Vec<Task> {
        self.tasks.values().cloned().collect()
    }

    fn find_by_id(&self, id: u64) -> Option<Task> {
        self.tasks.get(&id).cloned()
    }

    fn add(&mut self, title: String, description: String) -> Task {
        self.last_id += 1;
        let task = Task {
            id: self.last_id,
            title,
            description,
            is_completed: false,
        };
        self.update(task.clone());
        task
    }

    fn update(&mut self, task: Task) {
        self.tasks.insert(task.id, task);
    }

    fn delete(&mut self, id: u64) {
        self.tasks.remove(&id);
    }
}
