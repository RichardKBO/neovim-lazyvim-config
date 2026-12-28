# Runners e geradores no Neovim

`Espaço → p → n` reúne os modelos na raiz `~/nvim/Projetos` ou em `NVIM_PROJECTS_ROOT` quando configurada. Dart e Elixir reutilizam seus modelos do catálogo. Os novos modelos são Zig com `zig init`, SQL com um script SQLite em memória, HTML com uma página inicial e CSS com folha de estilos e página de prévia. O modelo Zig usa o manifesto gerado pela ferramenta e ignora os diretórios de build. A geração continua pelo fluxo existente de confirmação, preparação em diretório temporário, verificação de colisões e abertura do arquivo inicial.

| Linguagem | Arquivos detectados | F6 | F7 e menu global |
|---|---|---|---|
| Dart e Flutter | `.dart`, `pubspec.yaml` | Executa o `main()` do arquivo ou resolve entradas em `bin`, `example` e `tool`. Em Flutter, usa `flutter run --no-pub` com a entrada. Arquivos `_test.dart` executam o teste contextual. | Menu contextual, testes e modelos em `Espaço d m` ou `:DartMenu`. |
| Elixir | `.ex`, `.exs`, `.eex`, `.heex` | Executa scripts isolados com Elixir e scripts em projetos Mix a partir da raiz. Seleciona entre entradas em `scripts/`. Arquivos `_test.exs` executam `mix test`. | Menu contextual, testes e modelos em `Espaço x m` ou `:ElixirMenu`. |
| Zig | `.zig`, `.zon` | Consulta os passos de `build.zig` e executa o passo `run` ou um `run-*` escolhido. Para um projeto sem `build.zig`, resolve `main()` e usa `zig run` com a libc para o alvo local. | Menu contextual, compilação, testes, depuração e modelos em `Espaço z m` ou `:ZigMenu`. |
| SQL | `.sql`, `.mysql` | Usa o motor indicado pelo contexto ou apresenta a escolha. SQLite oferece bancos encontrados e a opção `:memory:`. O CRUD em memória usa a configuração SQLite e executa a partir da raiz para resolver os `.read`. | Menu contextual e modelos em `Espaço p q` ou `:SQLMenu`. |
| HTML | `.html`, `.htm`, `.xhtml` | Abre a página no navegador padrão. | Menu contextual e modelos em `Espaço h m` ou `:HTMLMenu`. |
| CSS | `.css`, `.scss`, `.less` | Procura a página que referencia a folha, inclusive no projeto correspondente na pasta HTML. Se houver mais de uma página, apresenta as opções. | Menu contextual e modelos em `Espaço h c` ou `:CSSMenu`. |

O F6 guarda a origem e verifica arquivos não salvos antes da execução. Os terminais dos novos runners são identificados por aba e linguagem. Uma segunda chamada durante a execução traz a janela do próprio runner e informa que o job está ativo. Após a saída, uma nova execução reutiliza essa janela com outro buffer. Os comandos passam argumentos como lista, inclusive para caminhos com espaços. A Central `:Atalhos` exibe o menu e as operações do tipo de arquivo aberto.

Em Dart, F5 e F8 usam o adaptador do SDK. Em Zig, F8 compila em um prefixo temporário ou prepara um executável isolado e reutiliza o CodeLLDB já instalado. Ambos pararam no breakpoint e permitiram continuar. O launcher de depuração do ElixirLS 0.31.1 tentou baixar a própria implementação via `Mix.install` no teste offline. A depuração do Elixir ficou pendente, e os fluxos de executar e testar usam Elixir/Mix com o Expert como LSP.

## Verificação

Os atalhos foram executados no Neovim 0.12.6 dentro do laboratório `~/.local/state/nvim-runners-2026-12-13.bISjLlpe/`. Os projetos, terminais e caches estavam isolados por Bubblewrap e a rede externa estava bloqueada. O teste criou e abriu um projeto de cada uma das seis linguagens pelo `Espaço → p → n`. O projeto Zig gerado executou pelo `build.zig`; o CRUD Zig sem manifesto executou a partir de um arquivo do modelo. Os CRUDs Dart e Elixir executaram a partir de arquivos internos e o SQL produziu os dados de demonstração na sessão em memória. A rota MySQL foi verificada com um cliente de teste local, sem acessar um banco. A prévia produzida por HTML e CSS apontou para a página esperada, que foi renderizada em Firefox headless com o estilo carregado.

A escolha entre dois executáveis Dart, o cancelamento, a proteção de buffer não salvo e a preservação de um terminal alheio também foram testados. Os caminhos anteriores de F6 para `.cs`, `.py`, `.java`, `.go`, `.rs`, `.kt`, `.rb`, `.c`, `.cc`, `.cpp`, `.cxx`, `.php`, `.swift` e `.ts` permaneceram no dispatcher existente. A configuração de temas, o lock de plugins e o índice Git foram preservados. As saídas dos testes ficam no diretório `result/` do laboratório.

O F7 acionou testes reais em Dart, Elixir e Zig. O F5 e o F8 marcaram breakpoint, pararam e continuaram a execução no Dart CLI e no Zig. A integração com dispositivo Flutter ficou fora do teste. O dispatcher anterior também foi inspecionado para JavaScript, Lua, JSON e TSX, que não têm ação F6 própria. A sessão produtiva aberta em Zig recebeu as novas ações de F6, F7 e `Espaço → p → n`, com verificação de que a janela, o buffer, o tema e os clientes LSP continuavam os mesmos.

## Raiz do Explorer por projeto

No print das 17h23, o `vtsls` informou `/home/richard` como raiz do arquivo JavaScript, e o Explorer mostrou a árvore dessa pasta. `Espaço → e` e `Espaço → f → e` agora resolvem a raiz para o Explorer a partir de marcadores do projeto e da estrutura em `NVIM_PROJECTS_ROOT`. Isso cobre JavaScript, TypeScript, Dart, Elixir, Zig, SQL, HTML e CSS, inclusive projetos Zig sem `build.zig` na raiz configurada. `Espaço → E` continua abrindo o Explorer no diretório de trabalho.

O laboratório `~/.local/state/nvim-explorer-raiz-2026-12-13.wrDFSA36` validou as teclas, a troca entre projetos, um arquivo Dart avulso, a abertura explícita de pasta e o fluxo anterior de Rust. Na sessão do print, o painel existente passou para `~/nvim/Projetos/JavaScript/CRUD-Tarefas` sem mudar o diretório de trabalho, o buffer ou o LSP.

## Atalhos de JavaScript, TypeScript e Lua

O F6 estava mapeado no buffer do CRUD JavaScript, mas o dispatcher não tinha uma rota para `.js`. O JavaScript agora executa `start` ou `dev` da raiz do `package.json`, com seleção quando ambos existem. Sem esses scripts, usa o Node.js para executar a entrada declarada ou o arquivo atual. TypeScript continua usando o TSX local nos arquivos de linha de comando. Arquivos JSX e TSX também podem usar o script do projeto. O terminal reutiliza o executor de tarefas compartilhado e preserva alterações não salvas.

F5 e F8 usam o adaptador Node já instalado para JavaScript e TypeScript. F7 abre o menu da linguagem, com execução, testes do `package.json`, depuração e criação de projetos. `Espaço → j → s` e `Espaço → t → m` abrem os mesmos menus sem exigir um arquivo aberto. Lua ganhou execução contextual com F6 e menu com F7 ou `Espaço → p → l`.

O laboratório `~/.local/state/nvim-atalhos-node-2026-12-13.pVULd9hy` executou os CRUDs de JavaScript e Lua a partir de arquivos internos, os testes JavaScript pelo menu, arquivos CJS, MJS, TS e TSX, a seleção de scripts e o cancelamento. F5 e F8 pararam e continuaram a execução em JavaScript e TSX. O teste de regressão conferiu o despacho de F6 e os menus dos demais grupos já existentes. A sessão com `CRUD-Tarefas/src/main.js` recebeu os atalhos sem reabrir o buffer ou aplicar outro tema.
