# Atualização de ferramentas do Neovim em 26/12/2026

Foram instaladas as oito versões selecionadas do Mason e duas ferramentas gerenciadas fora dele. A validação usou Neovim 0.13.0, uma cópia da configuração efetiva, Bubblewrap, caches privados e rede bloqueada. Os testes foram repetidos com os executáveis nos caminhos definitivos.

| Ferramenta | Versão anterior | Versão instalada | Verificação final |
|---|---|---|---|
| LuaLS | 3.19.2 | 3.19.4 | Inicializou e retornou símbolos Lua. Logs e metadados foram redirecionados no laboratório. |
| NeoCMakeLSP | 0.12.0 | 0.12.1 | Documentou `project` em um `CMakeLists.txt`. |
| Ruff | 0.17.7 | 0.17.8 | Formatou código e sinalizou um import sem uso com o Pyright conectado. |
| StyLua | 2.6.0 | 2.7.0 | Formatou a amostra Lua. |
| debugpy | 1.8.22 | 1.8.23 | F5 e F8 pararam no breakpoint Python e continuaram até o fim. |
| rust-analyzer | 2026-12-07 | 2026-12-21 | Navegou de `main.rs` para a definição em `helper.rs`. |
| ZLS | 0.17.0 | 0.17.1 | Navegou entre arquivos usando Zig 0.17.1. |
| Tree-sitter CLI | 0.27.2 | 0.27.3 | Gerou uma gramática ABI 15, compilada e carregada pelo Neovim. |
| Expert | 0.2.6 | 0.2.7 | Processou um projeto Mix e retornou símbolos Elixir. |
| Delve | 1.27.2 | 1.28.0 | F5 e F8 pararam no breakpoint Go e continuaram até o fim. |

Os artefatos de release foram comparados com os hashes oficiais. O debugpy usou o wheel do PyPI para Python 3.12. O Delve foi compilado com Go 1.27.5 e o módulo foi conferido no Go checksum database. A instalação definitiva manteve o Delve em `~/go/bin/dlv` e o Expert em `~/.local/bin/expert`, apontando para a versão 0.2.7.

O `lazy-lock.json`, o tema, o índice Git e os 47 parsers foram conferidos por hash. O Mason manteve 25 pacotes e os recibos dos 17 pacotes fora da atualização. Após a confirmação, foram removidas as versões substituídas e o ambiente temporário, incluindo downloads, builds, caches e cópias de teste.
