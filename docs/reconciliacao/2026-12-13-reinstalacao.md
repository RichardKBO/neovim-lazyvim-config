# Reinstalação do Neovim — 13/12/2026

## Diretórios

- `~/nvim/config` contém o checkout de `RichardKBO/neovim-lazyvim-config` a partir da `main` em `0e33ed172bc1698f03d75da95b00e995708633c3`. O caminho XDG padrão aponta para esse checkout.
- `~/nvim/dados` reúne plugins, ferramentas do Mason, parsers e o executor C#. O diretório de dados padrão do Neovim aponta para ele.
- `~/nvim/Projetos` contém as 20 pastas por linguagem copiadas da instalação anterior. As origens em `~/Projetos` seguem disponíveis. `NVIM_PROJECTS_ROOT` permite escolher outra raiz explicitamente.
- Os 32 atalhos Bash incluem `nvim-projetos`, os aliases por linguagem e os atalhos SQL. As funções carregadas pelo Bash mantêm o diretório de trabalho ao sair do editor.

## Instalação e proveniência

Neovim 0.12.6 e CodeLLDB 1.12.3 foram obtidos de releases com SHA-256 conferido. Os pins originais do Lazy foram mantidos. Solarized Osaka veio do stash histórico `41c7867`, e `milli.nvim` foi fixado no commit disponível para o dashboard. A preferência anterior de tema não estava disponível localmente. O seletor `:Temas` salva novas escolhas na configuração ativa.

O Mason recebeu 24 pacotes em versões registradas no manifesto histórico. Go reutiliza Gopls e Delve externos. A integração Kotlin reutiliza o servidor 271.3588.0 e C# reutiliza Roslyn e NetCoreDbg. O executor de classes C# foi recompilado. Os runtimes .NET e ASP.NET Core 10.0.16 coexistem com o SDK e os runtimes .NET 11.

A automação diária do Kotlin apontava para scripts e unidades ausentes após a remoção da instalação anterior. O servidor foi reconectado ao editor. A automação permanece indisponível até recuperar os arquivos originais ou aprovar uma substituição testada.

O diff local de R03 foi aplicado aos módulos Rust, aos testes e ao relatório versionável. A cópia disponível de DOC-02 fornece as instruções históricas. A branch de instalação anterior, INDENT-01 e os artefatos da R04-FIX não estavam disponíveis nas fontes verificadas. A reinstalação não reabre as auditorias anteriores.

## Geradores de projeto

`:NovoProjeto` e `Espaço → p → n` funcionam a partir de um buffer vazio. O catálogo contém 78 modelos em 13 linguagens, além dos geradores nativos. Java oferece seus fluxos Maven e Gradle existentes. As opções nativas chamam os mesmos módulos dos menus por linguagem. Os modelos ficam em `tools/project-generator` e produzem projetos na raiz configurada.

| Linguagem | Menu global | Teclas após Espaço |
|---|---|---|
| C# | `:CSharpMenu` | `c m` |
| C++ | `:CPPMenu` | `c p` |
| Dart | `:DartMenu` | `d m` |
| Elixir | `:ElixirMenu` | `x m` |
| Go | `:GoMenu` | `g m` |
| Java | `:JavaMenu` | `j m` |
| JavaScript | `:JavaScriptMenu` | `j s` |
| Kotlin | `:KotlinMenu` | `k m` |
| PHP | `:PHPMenu` | `p h` |
| Python | `:PythonMenu` | `p m` |
| Ruby | `:RubyMenu` | `r b` |
| Rust | `:RustMenu` | `r m` |
| Swift | `:SwiftMenu` | `s f` |
| TypeScript | `:TypeScriptMenu` | `t m` |

Em um buffer Ruby, `Espaço → r → m` continua abrindo Ruby. No restante do editor, essa combinação abre Rust. Para criação, cada menu apresenta seus modelos ou seus geradores existentes. Ações como execução e depuração continuam a usar o arquivo ou projeto correspondente.

O catálogo reaproveita os modelos estáticos do Zed e as opções incluídas no SDK .NET. Os hashes em `origens.json` descrevem os arquivos de origem anteriores à retirada dos marcadores exclusivos do editor. Os modelos não copiam diretórios de configuração de IDE. O gerador mostra o destino antes de criar, recusa destinos ocupados e abre a entrada em uma aba própria. Dependências declaradas pelos modelos ficam para a etapa de build do projeto.

## Validação

Em laboratório com Bubblewrap, rede externa bloqueada e produção somente leitura, foram materializados os 78 modelos. Também foram verificadas recusa de duplicatas e nomes inválidos, preservação de buffer modificado e abertura do projeto novo. Os 14 comandos e os 14 atalhos de linguagem foram exercitados sem arquivo aberto. Uma sessão de terminal também recebeu as 14 sequências de teclas e confirmou a abertura dos respectivos menus. Os exemplos Go e Rust passaram em testes offline. CMake e Meson compilaram e passaram nos testes de C++. As APIs PHP e Python responderam a `/health`.

As evidências locais estão em `~/.local/state/nvim-restore-2026-12-13.gtn8w11U`. A validação de geração é distinta da compilação de todos os frameworks e da inspeção visual dos menus no COSMIC.
