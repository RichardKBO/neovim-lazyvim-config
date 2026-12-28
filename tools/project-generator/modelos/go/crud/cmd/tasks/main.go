package main

import (
	"fmt"
	"log"
	"os"

	"@MODULO@/internal/controllers"
	"@MODULO@/internal/repositories"
	"@MODULO@/internal/services"
	"@MODULO@/internal/views"
)

func main() {
	fmt.Println("CRUD de tarefas\nOs dados ficam em memória enquanto o programa estiver aberto.")
	taskRepository := repositories.NewInMemoryTaskRepository()
	taskService := services.NewTaskService(taskRepository)
	taskView := views.NewConsoleTaskView(os.Stdin, os.Stdout)
	taskController := controllers.NewTaskController(taskService, taskView)

	if err := taskController.Run(); err != nil {
		log.Fatal(err)
	}
}
