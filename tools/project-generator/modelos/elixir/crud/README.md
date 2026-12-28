# CRUD de tarefas em Elixir

Abra a pasta no Zed e execute **F6** ou use o ▶ em `scripts/run.exs`. O menu
permite criar, listar, consultar pelo ID, editar, concluir, reabrir e excluir
com confirmação. Os dados ficam em memória em um GenServer supervisionado.

- `Models` define as tarefas.
- `Repositories` define o comportamento de armazenamento e sua implementação.
- `Services` recebe o repositório e aplica as regras de negócio.
- `Controllers` expõe os casos de uso para a interface.
- `Views` lê as opções do terminal e mostra os resultados.

Use **Ctrl+Alt+Shift+T** para rodar a suíte ExUnit ou o ▶ ao lado de um teste.
