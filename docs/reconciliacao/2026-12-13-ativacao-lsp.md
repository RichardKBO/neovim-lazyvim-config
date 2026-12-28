# Ativação dos LSPs pendentes em 2026-12-13

Os módulos em `lua/languages/` entregam as configurações ao `nvim-lspconfig` pelo carregador `lua/plugins/workspace-lsp.lua`. O LazyVim ativa cada servidor no tipo de arquivo correspondente. A checagem do executável evita iniciar um servidor ausente, e as instalações versionadas são feitas separadamente da abertura de arquivos.

| Linguagem | Servidor e origem | Validação |
|---|---|---|
| HTML | `html`, executável do `vscode-langservers-extracted` 4.10.0 já presente no `json-lsp` do Mason. | Respondeu com documentação de `<header>` e símbolos do arquivo. |
| CSS | `cssls`, executável do mesmo pacote `json-lsp`. | Respondeu com documentação de `box-sizing` e símbolos do arquivo. |
| Dart | `dartls`, binário Dart do SDK do Flutter instalado. | Navegou de `bin/main.dart` à definição de `TaskController` em outro arquivo. |
| Elixir | Expert 0.2.6 já instalado, exposto por `~/.local/bin/expert`. | Inicializou o motor do Mix, respondeu à consulta de símbolos e documentou `String.trim`. |
| Zig | ZLS 0.17.0, instalado pelo Mason para o Zig 0.17.1 existente. | Respondeu com o tipo e navegou à definição de `TaskService` em outro arquivo. |
| SQL | SQLLens 0.5.0, npm local em `~/.local/opt/sqllens-language-server-0.5.0`. | Completou `WHERE`, sinalizou SQL inválido e retirou o diagnóstico após a correção. O comportamento foi exercitado em SQLite e MySQL sem conexão a banco. |

O Expert inicialmente encontrou os shims do Mise e tentou baixar uma toolchain no ambiente isolado. O módulo usa os binários globais já instalados pelo Mise quando o projeto não declara uma toolchain própria. Projetos com marcadores de versão mantêm a descoberta contextual do Expert. Dependências do Mix continuam sob o fluxo do projeto.

O `sqlls` 1.7.1 da receita Mason foi avaliado em laboratório. O pacote encerrou ao inicializar com Node 26.13.1 porque importa um subcaminho que a dependência `vscode-languageserver-protocol` instalada não exporta. O SQLLens passou no caso de uso local, com o dialeto do CRUD em `~/nvim/Projetos/SQL/CRUD-Tarefas/.sqllens.json`. Arquivos `.mysql` usam o dialeto MySQL pelo identificador LSP. Outros projetos podem declarar seu dialeto no próprio `.sqllens.json`. O executor SQL existente continua responsável pela execução.

O arquivo oficial do ZLS para Linux x86_64 foi conferido com SHA-256 `dfa4514e1868803fdf2ae56832c88b9d400094d70ea6bb136b57bcc91af10258`. O binário da instalação final tem SHA-256 `586f2b884ca7e4ecc6eecb1f910fb15cbb8561443aeb272396ddf5834893928b`.

O pacote npm do SQLLens foi conferido com a integridade `sha512-TFTCgqH5GGC6jGEUyY7aIHhbkxP0Iv7wn74xtwpHoYsrH7seX5EVWXrgLjN9GFUL3I519w2hoDz0kEII5u/uNw==`. A instalação usou `--omit=dev --ignore-scripts` e seu `package-lock.json` tem SHA-256 `ba0141e98ad42709adff7dc8f61479efd1658b7055046a4de7cffe8a355b6f4f`.

Os testes rodaram no Pop!_OS 24.04, Neovim 0.12.6, Bubblewrap, rede bloqueada durante validação e cópias da configuração efetiva. O download das duas ferramentas usou as origens indicadas acima no estágio isolado. Após a integração, foram conferidos os executáveis efetivamente instalados e as regressões em JSON, Python, Ruby, Go e TypeScript. O `lazy-lock.json`, a preferência de tema e o índice Git foram conferidos por hash. Registros privados em `~/.local/state/nvim-lsp-activate-2026-12-13.X7ve4syB/`.

Em 13/12/2026, o canal `latest` do npm apontava para `vscode-langservers-extracted` 4.10.0 e SQLLens 0.5.0. Os releases estáveis oficiais do Expert e ZLS eram 0.2.6 e 0.17.0. O arquivo do canal estável do Dart indicava 3.14.3. O Flutter 3.50.3 local coincidia com o HEAD do canal `stable` oficial, e o Zig 0.17.1 coincidia com a primeira versão estável do índice oficial do Zig. Todas essas versões correspondiam às observadas na máquina.
