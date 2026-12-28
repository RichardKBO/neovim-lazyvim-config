package main

import (
	"log"
	"net"
	"net/http"
	"os"

	"github.com/labstack/echo/v5"
)

func main() {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	router := echo.New()
	router.GET("/health", func(c *echo.Context) error {
		return c.JSON(http.StatusOK, map[string]string{"status": "ok"})
	})
	log.Fatal(router.Start(net.JoinHostPort("127.0.0.1", port)))
}
