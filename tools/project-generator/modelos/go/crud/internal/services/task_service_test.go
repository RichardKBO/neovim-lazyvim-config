package services_test

import (
	"errors"
	"testing"

	"@MODULO@/internal/repositories"
	"@MODULO@/internal/services"
)

func TestCreateAndValidation(t *testing.T) {
	s := services.NewTaskService(repositories.NewInMemoryTaskRepository())
	task, err := s.Create("  Estudar Go  ", "  Praticar  ")
	if err != nil || task.Title != "Estudar Go" || task.Description != "Praticar" {
		t.Fatalf("Create = %+v, %v", task, err)
	}
	if _, err := s.Create(" \t ", ""); !errors.Is(err, services.ErrEmptyTitle) {
		t.Fatalf("Create com título vazio: %v", err)
	}
	if got := len(s.List()); got != 1 {
		t.Fatalf("List retornou %d tarefas, quero 1", got)
	}
}

func TestUpdateToggleAndDelete(t *testing.T) {
	s := services.NewTaskService(repositories.NewInMemoryTaskRepository())
	task, _ := s.Create("Original", "")
	updated, err := s.Update(task.ID, " Novo ", " Descrição ")
	if err != nil || updated.Title != "Novo" || updated.Description != "Descrição" {
		t.Fatalf("Update = %+v, %v", updated, err)
	}
	completed, err := s.ToggleCompleted(task.ID)
	if err != nil || !completed.IsCompleted {
		t.Fatalf("ToggleCompleted = %+v, %v", completed, err)
	}
	reopened, err := s.ToggleCompleted(task.ID)
	if err != nil || reopened.IsCompleted {
		t.Fatalf("segunda chamada de ToggleCompleted = %+v, %v", reopened, err)
	}
	if err := s.Delete(task.ID); err != nil {
		t.Fatal(err)
	}
	if _, err := s.Find(task.ID); !errors.Is(err, services.ErrNotFound) {
		t.Fatalf("Find após Delete: %v", err)
	}
}

func TestInvalidUpdatePreservesTask(t *testing.T) {
	s := services.NewTaskService(repositories.NewInMemoryTaskRepository())
	task, _ := s.Create("Original", "")
	if _, err := s.Update(task.ID, "   ", "Nova descrição"); !errors.Is(err, services.ErrEmptyTitle) {
		t.Fatalf("Update com título vazio: %v", err)
	}
	current, err := s.Find(task.ID)
	if err != nil || current != task {
		t.Fatalf("Find = %+v, %v, quero %+v", current, err, task)
	}
}
