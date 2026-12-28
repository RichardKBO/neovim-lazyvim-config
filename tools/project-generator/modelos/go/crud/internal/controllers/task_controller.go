package controllers

import (
	"errors"
	"fmt"
	"io"
	"strconv"
	"strings"

	"@MODULO@/internal/services"
	"@MODULO@/internal/views"
)

var errInvalidID = errors.New("digite um ID numérico positivo")

type TaskController struct {
	service *services.TaskService
	view    views.TaskView
}

func NewTaskController(service *services.TaskService, view views.TaskView) *TaskController {
	return &TaskController{service: service, view: view}
}

func (c *TaskController) Run() error {
	for {
		c.view.ShowMenu()
		choice, err := c.view.Read("Escolha uma opção: ")
		if err == nil && choice != "0" {
			err = c.handle(choice)
			if err == nil {
				continue
			}
		}
		switch {
		case err == nil, errors.Is(err, io.EOF):
			c.view.ShowMessage("\nAté logo!")
			return nil
		case errors.Is(err, errInvalidID), errors.Is(err, services.ErrEmptyTitle), errors.Is(err, services.ErrNotFound):
			c.view.ShowMessage("\nErro: " + err.Error())
		default:
			return err
		}
	}
}

func (c *TaskController) handle(choice string) error {
	switch choice {
	case "1":
		c.view.ShowTasks(c.service.List())
	case "2":
		return c.createTask()
	case "3":
		return c.updateTask()
	case "4":
		return c.toggleCompleted()
	case "5":
		return c.deleteTask()
	case "6":
		return c.showTask()
	default:
		c.view.ShowMessage("\nOpção inválida. Escolha de 0 a 6.")
	}
	return nil
}

func (c *TaskController) createTask() error {
	title, description, err := c.readFields("Título: ", "Descrição (opcional): ")
	if err != nil {
		return err
	}
	task, err := c.service.Create(title, description)
	if err != nil {
		return err
	}
	c.view.ShowMessage(fmt.Sprintf("\nTarefa %d criada.", task.ID))
	return nil
}

func (c *TaskController) updateTask() error {
	id, err := c.readID()
	if err != nil {
		return err
	}
	current, err := c.service.Find(id)
	if err != nil {
		return err
	}
	c.view.ShowTask(current)
	title, description, err := c.readFields("Novo título: ", "Nova descrição (opcional): ")
	if err != nil {
		return err
	}
	task, err := c.service.Update(id, title, description)
	if err != nil {
		return err
	}
	c.view.ShowMessage(fmt.Sprintf("\nTarefa %d atualizada.", task.ID))
	return nil
}

func (c *TaskController) toggleCompleted() error {
	id, err := c.readID()
	if err != nil {
		return err
	}
	task, err := c.service.ToggleCompleted(id)
	if err != nil {
		return err
	}
	c.view.ShowTask(task)
	return nil
}

func (c *TaskController) deleteTask() error {
	id, err := c.readID()
	if err != nil {
		return err
	}
	task, err := c.service.Find(id)
	if err != nil {
		return err
	}
	c.view.ShowTask(task)
	answer, err := c.view.Read("Excluir esta tarefa? (s/N): ")
	if err != nil {
		return err
	}
	if !strings.EqualFold(answer, "s") {
		c.view.ShowMessage("\nExclusão cancelada.")
		return nil
	}
	if err := c.service.Delete(id); err != nil {
		return err
	}
	c.view.ShowMessage(fmt.Sprintf("\nTarefa %d excluída.", id))
	return nil
}

func (c *TaskController) showTask() error {
	id, err := c.readID()
	if err != nil {
		return err
	}
	task, err := c.service.Find(id)
	if err != nil {
		return err
	}
	c.view.ShowTask(task)
	return nil
}

func (c *TaskController) readFields(titlePrompt, descriptionPrompt string) (string, string, error) {
	title, err := c.view.Read(titlePrompt)
	if err != nil {
		return "", "", err
	}
	description, err := c.view.Read(descriptionPrompt)
	return title, description, err
}

func (c *TaskController) readID() (int, error) {
	value, err := c.view.Read("ID da tarefa: ")
	if err != nil {
		return 0, err
	}
	id, err := strconv.Atoi(value)
	if err != nil || id <= 0 {
		return 0, errInvalidID
	}
	return id, nil
}
