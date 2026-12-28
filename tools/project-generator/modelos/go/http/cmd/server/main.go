package main

import (
	"log"
	"net"
	"net/http"
	"os"
	"time"

	"@MODULO@/internal/health"
)

func main() {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	server := &http.Server{
		Addr:              net.JoinHostPort("127.0.0.1", port),
		Handler:           health.Handler(),
		ReadHeaderTimeout: 5 * time.Second,
	}
	log.Printf("API disponível em http://%s/health", server.Addr)
	log.Fatal(server.ListenAndServe())
}
