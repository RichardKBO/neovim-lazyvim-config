# CRUD de tarefas

Abra a pasta no Zed e pressione **F6**. O menu permite cadastrar, listar,
consultar por ID, editar, concluir, reabrir e excluir tarefas. A exclusão
pede confirmação. As tarefas ficam em memória durante a execução.

Cada tarefa tem ID, título, descrição opcional e situação. Títulos vazios
e IDs inválidos ou inexistentes produzem mensagens de erro.

## Organização

- **Modelo** guarda os dados de uma tarefa.
- **Repositório** define as operações de armazenamento. A implementação
  em memória entrega IDs crescentes e pode ser trocada na inicialização.
- **Serviço** aplica validações e executa as operações de negócio.
- **Controlador** encaminha as ações da interface ao serviço.
- **View** apresenta o menu, lê entradas e mostra resultados.

O arquivo de entrada monta essas dependências. Use **Ctrl+Alt+Shift+T**
a partir de um arquivo da linguagem para rodar os testes.
