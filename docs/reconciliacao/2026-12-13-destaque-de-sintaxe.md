# Restauração do destaque de sintaxe em 2026-12-13

O print de 15:14 mostrava o CRUD Python com fundo e barra do Dracula e código quase monocromático. Na sessão aberta, `colors_name` era `dracula` e o fundo `Normal` era `#282a36`. O parser Python carregava, mas não produzia capturas de sintaxe. A única consulta de destaque visível para Python era uma extensão do Night Owl. Ela não substituía a consulta base ausente.

O diretório `~/nvim/dados/site/queries` tinha 49 links, dos quais 46 apontavam para uma cópia temporária de instalação que já não existia. Os três links válidos de JSON5, Ninja e reStructuredText já apontavam à instalação definitiva. Os links quebrados foram redirecionados para caminhos relativos em `~/nvim/dados/lazy/nvim-treesitter/runtime/queries`, do commit `0195cd62fa89950f34c0e0d648ea7897ab85d4d3`. Isso recuperou consultas de cores, indentação, dobramento, injeções e escopo sem recompilar os 46 parsers existentes.

Elixir tinha uma lacuna independente. O parser estava ausente. Foi instalado apenas `elixir.so` na revisão `cb32ccbe17c67037b09e31bf9beb22cdae6ed8e9`, indicada pela tabela de parsers do plugin fixado. O código-fonte veio do repositório `elixir-lang/tree-sitter-elixir` com o SHA conferido. O instalador existente compilou a revisão no laboratório sem rede e verificou as consultas instaladas. SHA-256 de `elixir.so` na instalação `a80544f7c7e1115773228e2c3787e8772f7f13932411a8e665702dc345c4d6c2`.

## Verificação

- O teste com a instalação definitiva montada somente para leitura encontrou destaque em 28 amostras, abrangendo as 21 linguagens dos projetos e arquivos auxiliares. Os 47 parsers carregaram, e as consultas examinadas compilaram sem erro.
- Dracula, Takuya Clássico, Takuya Escuro, Tokyo Night Night, Retrobox e Synthwave aplicaram cores ao texto Python no laboratório. O Dracula ativo manteve a preferência atual e o fundo próprio do Neovim.
- Python, Rust e Elixir habilitaram indentação e dobras do Tree-sitter e retornaram objetos de texto para funções. Um Markdown com bloco Python carregou as injeções `markdown_inline` e `python`.
- Os dois buffers Python da sessão aberta foram atualizados pelo grupo de autocmds do Tree-sitter. O conteúdo, o estado de edição e os clientes LSP foram conferidos antes e depois do recarregamento.

Evidências privadas em `~/.local/state/nvim-highlight-2026-12-13.9CmcQax3/`. `links.json` registra os caminhos antigos e reparados. `results/before.json`, `after.json`, `combined.json`, `production-verified.json` e `live.json` registram a reprodução, as verificações e a atualização da sessão. O índice Git, o `lazy-lock.json`, o tema salvo e os arquivos dos 46 parsers anteriores foram verificados por hash.
