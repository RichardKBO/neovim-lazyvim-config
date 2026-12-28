# Verificação funcional dos LSPs em 2026-12-13

A rodada anterior verificou inicialização e consulta de símbolos. Esta rodada abre os mesmos 21 grupos de linguagens, CMake e TOML e verifica navegação, informações de tipo ou diagnósticos conforme o servidor. O Neovim 0.12.6 rodou sob Bubblewrap no Pop!_OS 24.04 com rede bloqueada, cópia da configuração efetiva e dados instalados somente para leitura. Os caminhos produtivos corrigidos foram conferidos também montados somente para leitura. Logs e evidências em `~/.local/state/nvim-lsp-semantic-2026-12-13.IqfCzHMI/`.

## Divergências corrigidas nos projetos

| Projeto | Antes | Depois |
|---|---|---|
| Python | A sessão aberta em `controllers/task_controller.py` tinha Pyright e Ruff conectados, sem raiz. Pyright reportava `reportMissingImports` para `services.task_service`. O teste abriu a partir da pasta `Projetos/Python` e reproduziu o aviso, o tipo desconhecido e a falta de definição e sugestões. | `Python/CRUD-Tarefas/pyrightconfig.json` identificou a raiz. Pyright resolveu `TaskService`, retornou a definição em outro arquivo e sugeriu `create`, `list_all` e `toggle`. Uma função que declarava `str` e retornava `42` produziu `reportReturnType` e o diagnóstico desapareceu após remover a função do buffer. Ruff também publicou `I001` em `main.py`. |
| PHP | Intelephense iniciou sem raiz e sinalizou quatro classes locais como indefinidas (`P1009`). | `PHP/CRUD-Tarefas/composer.json` identificou a raiz sem declarar dependências. O erro desapareceu e a definição de `TaskController` abriu em `controllers/TaskController.php`. O Composer validou o JSON com aviso de licença ausente. |
| Lua | LuaLS conectado sem raiz mostrou `Service.new` como desconhecido e não devolveu definição. | `Lua/CRUD-Tarefas/.luarc.json` identificou a raiz e a definição passou a apontar para `services/task_service.lua`. Os logs e metadados do LuaLS foram direcionados ao laboratório para evitar escrita na instalação Mason. |
| TOML | Taplo iniciou sem raiz, registrou `detached workspace` e marcou o `Cargo.toml` como excluído. | `Rust/CRUD-Tarefas/.taplo.toml` identificou a raiz. Taplo retornou símbolos e detectou a sintaxe inválida inserida só no buffer, com remoção dos diagnósticos ao restaurar o conteúdo. |

Os caminhos acima são relativos a `~/nvim/Projetos`. Essas correções usaram configurações nativas dos projetos de exemplo e foram verificadas de novo pelos caminhos efetivos. Outros projetos podem ter raízes e ambientes virtuais próprios.

## Cobertura funcional

| Linguagem | Resultado observado |
|---|---|
| C e C++ | clangd explicou os símbolos e navegou aos cabeçalhos dos respectivos projetos Meson. |
| C# | Roslyn explicou o construtor e navegou a `TaskController.cs`. A restauração offline da solução também passou com o cache NuGet existente. Um timeout inicial e um erro de mutex em tentativa de restauração foram condições do laboratório. |
| Go | gopls navegou do comando para `NewTaskService` no pacote `services`. |
| Java | JDTLS respondeu ao hover e navegou a `TaskController.java` com o JDK 25.0.2 dedicado. O log ainda registrou falha separada ao carregar bundles do `java-test`. |
| JavaScript e TypeScript | vtsls navegou da instanciação de `TaskController` ao arquivo de definição local. |
| JSON | jsonls leu o esquema local. Ao trocar um booleano por uma string, produziu o diagnóstico de tipo e o retirou após restaurar o buffer. |
| Kotlin | Kotlin LSP navegou a `TaskController.kt` após importar o projeto. A primeira tentativa falhou no lock de um cache Gradle montado somente para leitura. Com cópia gravável do cache e espera pela indexação, a navegação funcionou offline. |
| Lua, PHP, Python e TOML | Casos funcionais e resultados registrados na tabela anterior. |
| Ruby | Ruby LSP navegou a `task_service.rb`. O RuboCop reportou `Layout/EmptyLines`, um aviso de estilo. |
| Rust | rust-analyzer resolveu `TaskService` em `src/services/mod.rs` e retornou o tipo genérico. |
| Swift | SourceKit-LSP navegou a `Sources/TaskCore/Services/TaskService.swift`. |
| CMake | neocmakelsp documentou o comando `project` e respondeu à consulta de símbolos. |
| HTML e CSS | Sem cliente na configuração efetiva. Os executáveis do pacote JSON do Mason retornaram documentação sobre `<header>` e `box-sizing` quando ativados no laboratório. |
| Dart | Sem cliente na configuração efetiva. Com ativação temporária, aguardando o registro das capacidades, retornou o tipo e abriu `task_controller.dart`. |
| Elixir | Sem cliente na configuração efetiva. Com ativação temporária, o Expert compilou e inicializou o motor, documentou `String.trim` e retornou símbolos. |
| SQL e Zig | Sem cliente conectado e sem executável de LSP localizado no inventário local. |

## Pendência do Java

O extra do LazyVim passa todos os JARs de `mason/share/java-test` ao JDTLS. Os manifests de `com.microsoft.java.test.runner-jar-with-dependencies.jar` e `jacocoagent.jar` não declaram os metadados OSGi exigidos para essa lista. A distribuição do JDTLS também já contém `org.objectweb.asm_9.10.1.jar`, e dois nomes do plugin principal apontam ao mesmo arquivo. Um filtro testado no laboratório omitiu essas três entradas e duplicatas por caminho real. A falha de carga desapareceu e o comando de descoberta de testes respondeu que o CRUD Java não possui `src/test/java`. A execução via adaptador segue sem validação e o filtro ficou no laboratório.

Os testes verificaram as operações registradas. A cobertura não inclui depuração, interfaces interativas nem todos os recursos anunciados pelos servidores. Tentativas iniciais com timeout ou capacidades ainda não registradas foram mantidas como evidência e substituídas na matriz pelos casos com o servidor pronto.
