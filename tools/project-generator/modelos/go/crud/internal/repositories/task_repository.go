package repositories

import "@MODULO@/internal/models"

type TaskRepository interface {
	Create(title, description string) models.Task
	FindAll() []models.Task
	FindByID(id int) (models.Task, bool)
	Update(id int, title, description string) (models.Task, bool)
	ToggleCompleted(id int) (models.Task, bool)
	Delete(id int) bool
}
