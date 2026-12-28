package repositories

import (
	"sort"
	"sync"

	"@MODULO@/internal/models"
)

type InMemoryTaskRepository struct {
	mu     sync.RWMutex
	tasks  map[int]models.Task
	nextID int
}

func NewInMemoryTaskRepository() *InMemoryTaskRepository {
	return &InMemoryTaskRepository{tasks: make(map[int]models.Task)}
}

func (r *InMemoryTaskRepository) Create(title, description string) models.Task {
	r.mu.Lock()
	defer r.mu.Unlock()

	r.nextID++
	task := models.Task{ID: r.nextID, Title: title, Description: description}
	r.tasks[task.ID] = task
	return task
}

func (r *InMemoryTaskRepository) FindAll() []models.Task {
	r.mu.RLock()
	defer r.mu.RUnlock()

	tasks := make([]models.Task, 0, len(r.tasks))
	for _, task := range r.tasks {
		tasks = append(tasks, task)
	}
	sort.Slice(tasks, func(i, j int) bool { return tasks[i].ID < tasks[j].ID })
	return tasks
}

func (r *InMemoryTaskRepository) FindByID(id int) (models.Task, bool) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	task, found := r.tasks[id]
	return task, found
}

func (r *InMemoryTaskRepository) Update(id int, title, description string) (models.Task, bool) {
	r.mu.Lock()
	defer r.mu.Unlock()

	task, found := r.tasks[id]
	if !found {
		return models.Task{}, false
	}
	task.Title = title
	task.Description = description
	r.tasks[id] = task
	return task, true
}

func (r *InMemoryTaskRepository) ToggleCompleted(id int) (models.Task, bool) {
	r.mu.Lock()
	defer r.mu.Unlock()

	task, found := r.tasks[id]
	if !found {
		return models.Task{}, false
	}
	task.IsCompleted = !task.IsCompleted
	r.tasks[id] = task
	return task, true
}

func (r *InMemoryTaskRepository) Delete(id int) bool {
	r.mu.Lock()
	defer r.mu.Unlock()
	if _, found := r.tasks[id]; !found {
		return false
	}
	delete(r.tasks, id)
	return true
}
