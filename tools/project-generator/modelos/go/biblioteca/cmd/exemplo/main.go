package main

import (
	"flag"
	"fmt"

	"@MODULO@/texttools"
)

func main() {
	text := flag.String("texto", "Olá, Go!", "texto para contar as palavras")
	flag.Parse()
	fmt.Printf("Palavras: %d\n", texttools.WordCount(*text))
}
