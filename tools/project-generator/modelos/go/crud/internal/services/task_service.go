package services

import (
	"errors"
	"fmt"
	"strings"

	"@MODULO@/internal/models"
	"@MODULO@/internal/repositories"
)

var (
	ErrEmptyTitle = errors.New("o título não pode ficar vazio")
	ErrNotFound   = errors.New("tarefa não encontrada")
)

type TaskService struct {
	repository repositories.TaskRepository
}

func NewTaskService(repository repositories.TaskRepository) *TaskService {
	return &TaskService{repository: repository}
}

func (s *TaskService) Create(title, description string) (models.Task, error) {
	title = strings.TrimSpace(title)
	if title == "" {
		return models.Task{}, ErrEmptyTitle
	}
	return s.repository.Create(title, strings.TrimSpace(description)), nil
}

func (s *TaskService) List() []models.Task {
	return s.repository.FindAll()
}

func (s *TaskService) Find(id int) (models.Task, error) {
	task, found := s.repository.FindByID(id)
	return taskResult(task, found, id)
}

func (s *TaskService) Update(id int, title, description string) (models.Task, error) {
	title = strings.TrimSpace(title)
	if title == "" {
		return models.Task{}, ErrEmptyTitle
	}
	task, found := s.repository.Update(id, title, strings.TrimSpace(description))
	return taskResult(task, found, id)
}

func (s *TaskService) ToggleCompleted(id int) (models.Task, error) {
	task, found := s.repository.ToggleCompleted(id)
	return taskResult(task, found, id)
}

func (s *TaskService) Delete(id int) error {
	if !s.repository.Delete(id) {
		return fmt.Errorf("%w: %d", ErrNotFound, id)
	}
	return nil
}

func taskResult(task models.Task, found bool, id int) (models.Task, error) {
	if !found {
		return models.Task{}, fmt.Errorf("%w: %d", ErrNotFound, id)
	}
	return task, nil
}
