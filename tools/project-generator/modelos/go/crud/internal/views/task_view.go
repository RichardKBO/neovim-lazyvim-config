package views

import "@MODULO@/internal/models"

type TaskView interface {
	ShowMenu()
	Read(prompt string) (string, error)
	ShowTasks(tasks []models.Task)
	ShowTask(task models.Task)
	ShowMessage(message string)
}
