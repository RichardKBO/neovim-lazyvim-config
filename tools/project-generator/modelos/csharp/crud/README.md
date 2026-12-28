# CRUD de tarefas

Abra esta pasta no Zed e pressione **F6**. O menu permite cadastrar, listar,
consultar por ID, editar, concluir, reabrir e excluir tarefas. A exclusão
pede confirmação. As tarefas ficam em memória durante a execução.

Use o botão ▶ em `Main` ou `F6` para digitar no menu pelo terminal do Zed. Para inspecionar o código, marque um breakpoint com `F5` e abra a depuração com `Shift+F9`. O console do depurador exibe a saída do programa.

## Organização

- **Models** define os dados de uma tarefa.
- **Repositories** define a interface de armazenamento e sua implementação em memória.
- **Services** aplica as regras e validações.
- **Controllers** encaminha as ações para os casos de uso.
- **Views** lê as opções do terminal e apresenta os resultados.

`Program.cs` monta as dependências. `Solution.slnx` reúne o executável e o
projeto xUnit. Para rodar a suíte a partir de um arquivo C# no Zed, use
**Ctrl+Alt+Shift+T**.
