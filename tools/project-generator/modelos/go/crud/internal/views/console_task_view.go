package views

import (
	"bufio"
	"fmt"
	"io"
	"strings"

	"@MODULO@/internal/models"
)

type ConsoleTaskView struct {
	input  *bufio.Reader
	output io.Writer
}

func NewConsoleTaskView(input io.Reader, output io.Writer) *ConsoleTaskView {
	return &ConsoleTaskView{input: bufio.NewReader(input), output: output}
}

func (v *ConsoleTaskView) ShowMenu() {
	fmt.Fprint(v.output, `
  1. Listar tarefas
  2. Criar tarefa
  3. Editar tarefa
  4. Alternar conclusão
  5. Excluir tarefa
  6. Buscar tarefa por ID
  0. Sair

`)
}

func (v *ConsoleTaskView) Read(prompt string) (string, error) {
	if _, err := fmt.Fprint(v.output, prompt); err != nil {
		return "", err
	}
	line, err := v.input.ReadString('\n')
	if err != nil && !(err == io.EOF && line != "") {
		return "", err
	}
	return strings.TrimSpace(line), nil
}

func (v *ConsoleTaskView) ShowTasks(tasks []models.Task) {
	if len(tasks) == 0 {
		v.ShowMessage("Nenhuma tarefa cadastrada.")
		return
	}
	for _, task := range tasks {
		v.ShowTask(task)
	}
}

func (v *ConsoleTaskView) ShowTask(task models.Task) {
	status := "pendente"
	if task.IsCompleted {
		status = "concluída"
	}
	fmt.Fprintf(v.output, "\n[%d] %s — %s\n", task.ID, task.Title, status)
	if task.Description != "" {
		fmt.Fprintf(v.output, "    %s\n", task.Description)
	}
}

func (v *ConsoleTaskView) ShowMessage(message string) {
	fmt.Fprintln(v.output, message)
}
