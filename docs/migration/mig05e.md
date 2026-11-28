# MIG-05E — ownership e gerenciadores externos

APROVADO no escopo de contratos, planejador puro e laboratório de dados. Nenhum
gerenciador, SDK, LSP, DAP, plugin ou programa de pacote foi instalado/executado.
Não houve downloads, atualização, sudo, cópia de projetos, commit, push, PR ou merge.
CLI produtiva permanece `validate`, `plan`, `preflight`, sempre sem instalação.

Worktree `~/.config/nvim-migration-bootstrap`, branch `feat/migration-bootstrap`,
HEAD `0e33ed172bc1698f03d75da95b00e995708633c3`.

## Matriz e autoridade dos dados

A [matriz completa](mig05e-matrix.md) cobre **88 dependências e 62 plugins**:
função, versão fixa ou pendente, instalador, origem/mecanismo, fixação, dependências
e ordem, local/PATH, configurador/consumidor, conflitos, verificação e recuperação.
Estratégias comuns estão junto à respectiva família; informações específicas
estão nas linhas. Ela é uma saída derivada, não outro manifesto de instalação.

`dependencies.json` continua autoridade única sobre ferramentas, versões,
origens, integridade, owners e dependências declaradas. Recebeu apenas metadados
`integration`, contratos comuns `management` e relações de conflito. Nenhuma
versão, origem, owner, enablement, package_id, digest ou contrato MIG-05D anterior
foi substituído. O fechamento reconstrói os dados anteriores e confere seu hash.

`plugin-sources.json` e `lazy-lock.json` permanecem intactos, com 62 referências.
O fork Roslyn continua `RichardKBO/roslyn.nvim`, commit
`d75930cc63bd5e3fb0cc9961965351e554e772f5`. O lock fixa Git dos plugins; não fixa
os 26 executáveis/pacotes Mason, seus registries, receitas ou dependências transitivas.

Há 12 autoridades existentes, sem redistribuir ferramentas entre gerenciadores:

| Autoridade | Dependências do inventário |
|---|---:|
| APT | 17 |
| Bootstrap/manual/build | 21 |
| Lazy (seed) | 1 |
| Mise | 3 |
| npm | 7 |
| gem | 5 |
| SDKMAN | 3 |
| Rustup | 1 |
| Swiftly | 1 |
| pipx | 2 |
| .NET tools | 1 |
| Mason | 26 |

O catálogo possui 14 contratos de gerenciadores: os 12 acima mais **Cargo** e
**uv**. Cargo é componente/consumidor da toolchain Rust, sem instalação independente
adicionada. uv não consta como ferramenta instalada nas 88 entradas; versão,
origem, instalador e localização ficam nulos/pendentes. Reconhecer `uv.lock` no
código Python não comprova instalação de uv. pipx conserva Meson e o CMake LSP
legado inativo; não foi substituído por uv.

Os 11 componentes derivados distinguem Cargo, rustc/rustfmt/Clippy, possível
rust-analyzer da toolchain, RubyGems, seed npm, SourceKit, LLDB, clangd Swift e
JBR Kotlin. Versão/origem do provider não se tornam automaticamente versão/origem
independentes do componente. Bundler, Composer, Maven, Gradle, Go e .NET também
têm papéis de gerência de dependências de projetos, sem receber ownership das
ferramentas externas que apenas consomem seus runtimes.

## Planejador e controles implementados

`ownership.py` valida cobertura, schemas estritos, um identity/owner por ferramenta,
método compatível com owner, referências a providers, conflitos e caminhos portáteis.
Recusa comandos adicionados como receita, políticas de atualização/instalação
automática e duplicação de versões no cadastro de gerenciadores. Pedidos de
consumidores com versão/instalador divergentes geram conflitos, sem escolher um
vencedor ou `latest`. Versões flutuantes são rejeitadas.

O plano recebe `management_plan`, com a matriz, pendências, conflitos e SHA-256
determinístico. `effects=[]`, `executable=false`; nenhum comando de instalação,
verificação real ou ativação de PATH é emitido. Schemas antigos sem integração
continuam legíveis; remover o contrato management mantendo linhas integradas falha.

A ordem efetiva acrescenta edges de provider sem duplicar `depends_on` no
inventário. npm depende de Node; gems de Ruby; SDKMAN, Rustup, Swiftly e pipx
precedem seus dependentes. A ordem conjunta distingue dependências e plugins:
`lazy.nvim` precede o checkout de `mason.nvim`, que precede seus pacotes externos.
`mason-lspconfig.nvim` é configurador, não substitui o instalador Mason.

São **149 unidades únicas para 150 registros**: o seed e o plugin `lazy.nvim`
referem-se à mesma unidade, com origem/owner/commit consistentes. A ordem por
dependência e a ordem conjunta por unidade são expostas separadamente. Nenhuma
dessas unidades foi instalada. Providers desabilitados bloqueiam o uso; não são
ativados automaticamente para satisfazer o grafo.

As seis dependências inativas e os três plugins inativos mantêm flags originais.
TypeScript/TSX de fixture permanecem `fixture-only`, sem raiz de projeto inventada,
criação de projeto ou intenção de instalação global. Os planos por linguagem
marcam o que foi selecionado sem esconder o restante da matriz.

## Locais, seleção e conflitos

Os caminhos são templates HOME/XDG/REPO ou nulos, nunca `/home/richard`, `/mnt/Dados`
ou caminhos produtivos da origem. Raízes `proposal` são decisões de desenho ainda
inativas; `consumer-source` registra endpoint do código, não uma instalação
confirmada. Raízes nativas de Mise/SDKMAN/Rustup/Swiftly/npm/gem/pipx não foram
inventadas: dependem de auditoria. Não foi interpretada configuração shell privada.
Mason/Lazy têm layout proposto que ainda exige confirmar `stdpath(data)`/appname.

A política de todas as famílias mantém oito proibições: instalação automática,
atualização automática, versões flutuantes, overwrite, remoção de pacotes
compartilhados, ativação de PATH, seleção de maior/latest e execução real.
Isso é política do bootstrap planejado; não afirma que o Lua produtivo foi alterado.

Treze grupos estão documentados na matriz, com referências e evidências locais:

- **clangd:** sistema 18, alternativa Swift 21 e Mason 23.1.0 são rótulos históricos
  preservados. Mason mantém a autoridade inventariada; executável efetivo do LSP
  e PATH continuam pendentes. Não remover alternativas.
- **Node/Ruby e seed npm:** Mise mantém Node 24.22.0 e Ruby 4.0.7. npm 11.19.1 tem
  sua autoridade própria; não foi provado que o seed fornecido por Node seja essa
  versão. Evitar bootstrap circular e instalação global sem scope/prefix auditados.
- **JDK:** JDK de projetos permanece APT, com alternativa 21 inativa. SDKMAN mantém
  Gradle/Maven/compilador Kotlin; o JBR do servidor Kotlin é outro papel. Não tomar
  ownership do JDK via Mise/SDKMAN nem inferir JDK de projeto do runtime servidor.
- **rust-analyzer:** pacote Mason 2026-10-19 versus possível componente Rustup.
  Toolchain Rust 1.99.0 não fixa por inferência versão independente de Cargo/RA.
  A configuração do LSP não resolve aqui qual executável estará selecionado.
- **Python:** sistema como baseline, Python Mise 3.14.8 opt-in inativo, intérprete
  do projeto e Python interno do debugpy são papéis distintos. uv não foi inferido.
- **CMake:** preservar o endpoint `cmake-4.4.4`; o CMake do sistema não é removido.
- **CodeLLDB/Kotlin/Muon:** permanecem externos ao Mason. O filtro CodeLLDB e
  `mason=false` do Muon foram apenas lidos, sem editar configuração ativa.
- **Roslyn:** pacote .NET tools e endpoint explícito
  `${HOME}/.dotnet/tools/roslyn-language-server` separados do plugin/configurador.
- **Lazy bootstrap:** o código existente clona `stable` quando o manager falta e
  habilita checker. Isso foi registrado como gate de integração pendente; não se
  afirmou que o checker instala atualizações, nem se modificou o Lua produtivo.
- **Mason automático:** ensure_installed/integrações exigem gate controlado e
  receitas/artefatos selados antes de iniciar consumidores. Commit do plugin não basta.
- **Kotlin ativo:** scanner legado escolhe maior versão; futura seleção/rollback
  precisam de referência explícita. Kotlin LSP 271.2085.0 não foi reinstalado/atualizado.
- **Tree-sitter:** plugin, gerador CLI Mason e artefatos de gramática têm contratos
  diferentes; inputs de build permanecem pendentes.

Os dois itens Node/Ruby e seed npm são grupos distintos no JSON, totalizando 13.
Conflitos de PATH/consumidor não são resolvidos silenciosamente pela ordem de
instalação. `path_resolution.verified` permanece falso em todas as linhas.

## Prontidão para a próxima implementação

| Estado | Gerenciadores | Significado e limites |
|---|---|---|
| `lab-core-available` | Bootstrap/manual/versionados | Motor de arquivos sintéticos existe e foi validado na MIG-05D. Downloader/adaptador produtivo não implementado; licenças, plataforma e ativação continuam bloqueadas. |
| `contract-ready` | Lazy, Mise, npm, gem, pipx, .NET tools | Contratos e grafo suficientes para iniciar adaptadores **com fixtures**. Antes de invocar programas reais, faltam validação da API da versão, escopo, paths, seed/runtime, integridade e rollback nativos descritos na matriz. Não significa adaptador implementado ou apto a instalar. |
| `audit-required` | APT, SDKMAN, Rustup, Swiftly, Mason, Cargo, uv | Auditoria adicional antes da implementação operacional: Mint/repositórios/package revisions; versões ausentes de SDKMAN/Rustup; candidates/components/targets; plataforma Swift; registry/receitas/transitivos Mason; componentes Cargo; inventário inexistente de uv. |

Nenhum gerenciador está aprovado para instalação produtiva. A release real do
Mint/ASUS continua desconhecida, `approved_releases` vazio, e as 86 dependências
não resolvidas continuam assim. Os dois registros resolvidos são pins de fontes,
não executáveis homologados no notebook. Bloqueios de notices/runtime da MIG-05D
não foram reabertos ou removidos por esta reconciliação de ownership.

## Testes e evidências

APROVADO: **30 testes novos + 31 regressões direcionadas = 61 métodos distintos**,
sem skips. As primeiras rodadas foram preservadas em logs separados, sem contagem
dupla. Python de sistema com `-I -B`, HOME/XDG/TMPDIR isolados. Nenhuma descoberta
indiscriminada de suites históricas ou execução de Neovim/gerenciadores.

Novos cenários: matriz 88/62; unidade Lazy única; colisões de owner/versão; pedido
flutuante; purl Mason divergente; plugin pin versus executable pin; fork Roslyn;
edges, ciclos e providers ausentes/desabilitados; ordem plugin Mason→pacote;
configurador versus instalador; opcionais/fixtures; uv/Cargo; JDK versus JBR;
políticas sem auto-update; paths/escapes; campos de comando proibidos; conflitos;
idempotência com entrada reordenada; ausência de mutação de input/ambiente;
subprocessos, rede e escrita bloqueados por mocks durante planejamento; compatibilidade
de dados legados e rejeição de downgrade que remova management deixando linhas integradas.

Regressões: 15 de manifestos, dez de planejamento, três da CLI somente de leitura
e três de contratos anteriores. A CLI manteve validate/plan e recusou os comandos
gerais apply/verify/resume/recover. As baterias MIG-05D de arquivos/instalação
sintética não foram repetidas: esse motor não foi modificado.

Evidência privada ignorada:
`.local/migration-evidence/mig05e-20261117T164936929727Z/`.
Inclui snapshots, matriz JSON derivada, cobertura/digest da renderização, seleção
de testes/logs, consistência dos dados anteriores e integridade. `SHA256SUMS` sela
evidências; `payload-SHA256SUMS` sela o payload atual. Backups/evidências anteriores
não foram reescritos. Não há tickets, credenciais ou projetos nos manifestos.

## Preservação e parada

Branch/HEAD, índices, sete stashes e três worktrees preexistentes preservados.
Origem segue com 17 staged e oito unstaged. Neste worktree, staging vazio e
`.gitignore` com sua alteração anterior. Lua, shell, lockfile, temas, Lualine, T02,
Kotlin produtivo e projetos não foram modificados. Preferência dinâmica é comparada
com o início desta missão e sempre preservada sem restaurar hashes históricos;
qualquer variação observada consta separadamente em `integrity.json`.

Próxima proposta: auditorias específicas dos providers e contratos marcados como
pendentes, usando evidências e fixtures existentes. Adaptadores reais, instalações,
publicação e MIG-DADOS-02 exigem escopo/autorização próprios. PARAR após o checkpoint
MIG-05E, sem iniciar outra missão automaticamente.
