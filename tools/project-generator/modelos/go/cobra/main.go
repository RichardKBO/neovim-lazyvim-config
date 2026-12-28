package main

import (
	"fmt"
	"os"

	"github.com/spf13/cobra"
)

func main() {
	var name string
	root := &cobra.Command{
		Use:   "greet",
		Short: "Cumprimenta quem executa o programa.",
		Run: func(cmd *cobra.Command, args []string) {
			fmt.Fprintf(cmd.OutOrStdout(), "Olá, %s!\n", name)
		},
	}
	root.Flags().StringVarP(&name, "nome", "n", "Go", "Nome a cumprimentar")
	if err := root.Execute(); err != nil {
		os.Exit(1)
	}
}
