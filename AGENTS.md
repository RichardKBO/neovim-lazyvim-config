# Instruções para agentes — Neovim/LazyVim

Configuração modular de Neovim/LazyVim. Este arquivo consolida regras permanentes,
decisões vigentes e checkpoints históricos; atualização documental DOC-02 de 2026-12-02.

## Escopo, autorização e fases

- A instrução atual do usuário define a missão. Autorizações anteriores continuam
  válidas dentro do mesmo escopo; não pedir confirmação novamente para trabalho já
  autorizado. Autorizações específicas de missões encerradas não autorizam novas missões.
- Separar auditoria, planejamento, implementação, homologação e publicação. Uma
  auditoria somente leitura não autoriza correções; laboratório aprovado não equivale
  a mudança produtiva, commit, push, PR, merge ou bootstrap homologado.
- Respeitar a fronteira de parada solicitada. Entregar resultados e próxima proposta;
  não iniciar a missão seguinte automaticamente. Solicitar autorização para ampliar
  escopo, instalar/atualizar/remover ferramentas ou executar ação destrutiva não autorizada.
- Quando houver revisão prévia exigida, preparar primeiro o resultado concreto e seu
  diff. Na DOC-02, somente este arquivo pode mudar no worktree documental; commit e
  integração na árvore produtiva aguardam revisão do usuário.

## Preservação Git e worktrees

- Antes de mutações, inspecionar branch/HEAD, `git status --short --branch`, diffs
  staged/unstaged, não rastreados, worktrees, stashes e preferências locais. Preservar
  o índice e cada alteração preexistente; nunca presumir árvore limpa.
- Trabalhar em worktree isolado quando a missão assim determinar ou para proteger
  alterações alheias. Registrar sua base exata. Criar worktree não autoriza trocar a
  branch, sobrescrever arquivos ou ajustar o índice de outro worktree.
- Não executar `git reset`, `git clean`, `git stash pop`, checkout/restore destrutivo,
  force-push, remoção de worktrees ou `git add .` sem autorização explícita. Não usar
  `git add -f` para publicar evidências privadas ou arquivos ignorados.
- Preservar `lazy-lock.json`, `tema-atual.json`, temas, Lualine e preferências atuais.
  Não restaurar preferências antigas para fazer hashes coincidirem. Se houver mudança
  externa, registrar o delta e sua autoria inconclusiva, sem sobrescrevê-la.
- Os sete stashes da origem são patrimônio histórico catalogado em
  `origin/preservation/stashes-cp28`, não uma contagem obrigatória no notebook.
  Reconciliação concluída não deve ser reiniciada; consultar apenas evidências pertinentes.
- Publicação é uma fase própria: branch de trabalho → commit → push → PR → merge,
  conforme autorização. Não criar PR vazio para auditoria sem mudança versionada.

## Arquitetura e responsabilidades técnicas

- Particularidades de linguagem pertencem a `lua/languages/<linguagem>/`. Colocar
  lógica em `lua/config/` ou `lua/plugins/` somente quando realmente compartilhada;
  manter carregadores pequenos e responsabilidades explícitas.
- Distinguir arquivo/buffer, cwd, projeto/crate, solução, workspace, biblioteca,
  dependência, target e artefato executável. Não selecionar silenciosamente o primeiro
  alvo como substituto de uma escolha contextual. Reutilizar metadados nativos.
- Preservar comportamento das outras linguagens e infraestrutura global. Corrigir
  problemas demonstrados com mudanças delimitadas; evitar refatorações preventivas
  e migrações de gerenciadores por conveniência.
- Criação de projetos não deve instalar frameworks, iniciar serviços ou gerar dados
  pessoais automaticamente. Projetos, backups e builds ficam fora da configuração;
  `~/Projetos` é a raiz local atual, respeitando overrides explícitos existentes.

## Ownership, pins e ferramentas externas

- Reutilizar instalações existentes. Identificar separadamente instalador/owner,
  configurador, provider/runtime e consumidor; presença ou ordem no PATH não prova
  qual executável o Neovim realmente utiliza. Registrar versão, caminho real e contexto.
- Uma autoridade por instalação. Não duplicar CodeLLDB, Kotlin LSP, Muon ou outras
  ferramentas externas no Mason, nem remover alternativas para resolver conflitos.
  Conferir o ownership observado na máquina e os contratos antes de propor mudanças.
- `lazy-lock.json` fixa commits de plugins; não fixa executáveis Mason, registries,
  receitas, gramáticas Treesitter ou transitivos. Manifestos de ferramentas, quando
  presentes na linha bootstrap, são a autoridade declarativa daquele escopo.
- Não inferir versões de componentes da versão do provider. Cargo/rustc/Rustfmt/Clippy
  podem pertencer à toolchain Rustup sem serem instalações independentes. Um proxy
  `rust-analyzer` Rustup não comprova que o componente esteja instalado.
- Em instalação/reprodução controlada, usar versões, origens e digests revisados;
  não resolver para `latest`, maior versão ou referência flutuante. Versão observada
  no notebook não atualiza automaticamente um pin ou manifesto histórico.
- Preservar o fork Roslyn `RichardKBO/roslyn.nvim` e o pin
  `d75930cc63bd5e3fb0cc9961965351e554e772f5`. Kotlin LSP `271.2085.0` tem evidência
  funcional no escopo registrado; seu gerenciador futuro não está implementado.
- Não alterar credenciais, contas, permissões ou configurações globais das IAs como
  efeito de um teste. Não incluir segredos, tickets, bancos de autenticação ou tokens
  em manifests, argv, logs, checkpoints ou Git.

## Plataformas, terminais e preferências visuais

- Alvos vigentes: Pop!_OS COSMIC e Linux Mint XFCE, usando COSMIC Terminal e XFCE
  Terminal respectivamente. Detectar host, release, sessão e recursos reais; não
  generalizar homologação de uma plataforma para a outra nem presumir blur/compositor.
- Kitty é opcional, sem dependência obrigatória de seus protocolos, variáveis ou
  hooks. Mecanismos personalizados incompatíveis com portabilidade estão descontinuados;
  não reintroduzi-los por stashes ou bootstrap. Retirar resíduos somente em missão de
  código autorizada, preservando as preferências visuais.
- T02 deixa de ser requisito produtivo. Preservar seus assets, testes e decisões
  históricas como evidência não significa ativá-la no notebook ou torná-la obrigatória.
- Preservar as preferências visuais atuais, catálogo de temas, prévia/cancelamento,
  persistência, ícones e componentes da Lualine. Não impor tema, fonte, opacidade,
  paleta, blur ou sincronização com o terminal para contornar um problema de linguagem.
- O registro local posterior à reconciliação descreve transparência portátil apenas
  no Neovim (`config.terminal_background`), sem Kitty/OSC 11. Não confundir esse estado
  com T02 histórica nem removê-lo incidentalmente. Nesta DOC-02 não se altera Lua.
- A preservação visual não impede uma mudança pedida explicitamente pelo usuário;
  nesse caso, registrar decisão nova e regressões pertinentes, sem apagar o histórico.

## Menus globais, contexto e atalhos

- Menus de gerenciamento/criação devem poder ser descobertos sem arquivo da linguagem
  quando esse fluxo existe. Condicionar somente as ações que exigem projeto, arquivo,
  ambiente ou target; explicar indisponibilidade e erros de resolução.
- Comando global, atalho contextual e help devem refletir a mesma funcionalidade.
  Manter contexto da janela/buffer de origem ao abrir seletores e cancelar diálogos.
- F5 é breakpoint, F6 execução contextual e F8 início/continuação de depuração onde
  suportados. F7 varia por linguagem; não inventar suporte uniforme nem substituir
  atalhos de outras linguagens. Conferir atalhos locais e Central `:Atalhos`.
- Geradores e operações de dependência devem proteger arquivos existentes e alterações
  não salvas, tratar colisões/autorreferências/duplicatas e preservar cancelamentos.
  Retorno não zero não prova ausência de efeitos: verificar manifests e lockfiles.
- Runners devem identificar seus próprios terminais/processos e não encerrar jobs
  alheios. Essas regras são critérios de aceitação; falhas pendentes continuam descritas
  nos checkpoints, sem serem apresentadas como funcionalidades corrigidas.

## Auditorias aprofundadas e economia de contexto

- Ler primeiro documentação, checkpoints e evidências existentes. Revalidar apenas
  deltas, falhas, nova plataforma ou preocupações demonstradas; justificar repetição
  de uma auditoria histórica. Não refazer instalação, reconciliação ou missões encerradas.
- Usar A como biblioteca e B como consumidor independente pela dependência nativa do
  ecossistema. Acrescentar C para workspace/múltiplos projetos, crates ou targets,
  incluindo variantes pertinentes, sem substituir a independência de A/B.
- Cobrir positivos/negativos, API pública/privada, generics/traits quando aplicáveis,
  módulos, build/run/test/lint/format, navegação entre projetos, rename nativo e plugin
  separadamente, DAP, seleção de alvos, A→B→A, cwd divergente e caminhos com espaços.
- Exercitar menus/geradores, cancelamento, duplicatas, colisões, dependência inválida,
  arquivos não salvos, falha de build e recuperação. Testar somente recursos existentes
  ou explicitamente planejados, distinguindo recusa suportada de funcionalidade ausente.
- Agrupar e aninhar verificações independentes por lote; paralelizar leituras/testes
  sem escrita concorrente ou estado compartilhado. Manter dependências, mutações,
  builds que disputem recursos e decisões de autorização em sequência controlada.
- Usar buscas focais, inventários, resumos com referências e logs separados; evitar
  despejar árvores completas ou repetir saídas extensas no contexto. Não ampliar a
  busca para históricos de agentes, segredos ou projetos pessoais sem necessidade autorizada.

## Laboratórios, execução e integridade

- Testar cópia verificável da configuração efetivamente usada, incluindo alterações
  locais relevantes; não testar somente `main` quando a produção divergir. Registrar
  revisão, hashes e toda neutralização aplicada ao runtime do laboratório.
- Separar HOME/XDG, estado, caches, logs, TMPDIR e builds. Usar Bubblewrap quando
  disponível para montar produção/ferramentas compartilhadas somente leitura e liberar
  escrita apenas no laboratório. Sem ele, documentar limites e proteção alternativa;
  não afirmar isolamento equivalente sem comprovação.
- Definir política de rede: negar acesso externo por padrão; permitir somente o que
  a missão explicitamente exigir, com escopo registrado. Reutilizar dependências locais,
  consultas offline e lockfiles preservados; gerar/alterar locks apenas em fixtures.
- Desabilitar instalações/atualizações automáticas de Rustup, Lazy, Mason, Treesitter
  e outros consumidores no laboratório. Não apontar dados graváveis para produção por
  symlink; instalações reutilizadas devem permanecer protegidas contra escrita.
- Usar timeouts por comando/sessão, registrar argumentos, cwd, executáveis, stdout,
  stderr e códigos de retorno. Distinguir exit code do processo, erro de protocolo e
  resultado do harness. Parar processos próprios sem afetar sessões do usuário.
- Conferir integridade antes/depois: fontes produtivas, preferências, lock, índice,
  status Git e instalações compartilhadas expostas ao teste. Registrar alterações
  autorizadas e externas separadamente; não reescrever ledgers antigos.
- Corrigir erros do harness separadamente dos defeitos do produto, preservando as
  tentativas anteriores e indicando sua substituição. Um negativo esperado aprovado
  como teste não transforma o comportamento defeituoso em funcionalidade aprovada.
- Ler testes antes de selecioná-los. Na linha bootstrap, não executar descoberta
  ampla (`unittest discover`): suites históricas podem iniciar programas reais. Usar seleção explícita,
  Python de sistema `-I -B` e HOME/XDG/TMPDIR descartáveis; venv já instalado pode ser
  usado em auditoria de linguagem se necessário e registrado, sem instalar pacotes.

## Classificação e evidência

| Resultado | Significado |
|---|---|
| APROVADO | Critério atendido no ambiente e alcance declarados, com evidência. |
| PARCIAL | Parte do critério comprovada; limites explícitos. |
| FALHOU | Comportamento observado contraria o critério, com reprodução. |
| PENDENTE | Verificação ou recurso ainda não executado/disponível. |
| INCONCLUSIVO | Evidência insuficiente, ambígua ou execução impedida. |

- Identificar inspeção, mock/callback controlado, CLI real, LSP/DAP real, laboratório,
  produção e validação visual humana. UI incorporada/teclas injetadas não aprovam
  estética, foco ou teclas físicas do terminal nativo; capacidades anunciadas não
  comprovam resultados reais. Não atribuir aprovação humana à concordância de uma IA.
- Integridade de cópia, autenticidade upstream, licença/notices, reprodutibilidade e
  funcionamento são verificações distintas; nenhum hash isolado aprova todas elas.

## Coordenação: usuário, ChatGPT, Codex, Gemini e Copilot

- Usuário: define objetivos, escopo e preferências; revisa mudanças e decide a
  integração/publicação quando exigido; realiza ou confirma validações humanas pendentes.
- ChatGPT: organiza roadmap/missões, consolida contexto e evidências, formula critérios
  e revisa conclusões; distingue orientação/proposta de ação efetivamente executada.
- Codex: executa inspeções, edições e testes autorizados no ambiente disponível;
  entrega diffs, evidências, limites e checkpoints verificáveis.
- Gemini: revisão independente e contraponto técnico quando designado; registra
  hipóteses e fontes, sem transformar parecer em alteração ou aprovação produtiva.
- Copilot: assistência no editor, sugestões, implementação delimitada ou revisão
  quando designado; alterações aceitas obedecem à mesma validação e proteção de estado.
- Papéis são de coordenação, não prova de acesso/ferramentas nem autorização para
  acionar outro agente. Apenas um escritor por worktree; ninguém edita simultaneamente
  os mesmos arquivos. Transferir autoria com branch/HEAD, staging/unstaged, arquivos,
  evidências, limitações, pendências e próxima ação. Resolver divergências por evidência
  e decisão do usuário, sem substituir silenciosamente o trabalho de outro agente.

## Documentação cumulativa e proveniência

- Manter README curto (limite vigente: 250 linhas); detalhes em `docs/`. Preservar
  histórico cumulativo, checkpoints e evidências privadas fora do Git. Não publicar
  bancos, caches ou logs integrais; usar referências sanitizadas e evidências mínimas.
- Registrar o que foi inspecionado, testado, alterado, homologado e publicado, com
  ambiente, fonte/revisão, resultado, limitações e próxima missão. Datas e contagens
  de snapshots históricos não são invariantes do estado atual.
- Base histórica do AGENTS: commit `87f31b19797a88466fb66683d6fd671d9c8216de`, blob
  `d32fddaab409d875e99a023476873874978f42ec`, idêntico à referência de migração e a
  `origin/feat/migration-bootstrap` na revisão local `dfca1f48889c425ff462195ed84762b9736f4964`.
- Fontes: README e `docs/auditorias/kotlin.md`; registros locais
  `docs/reconciliacao/2026-12-02-stashes.md` e `docs/ia.md`; documentos `docs/migration/` na revisão bootstrap
  acima, especialmente `mig05e.md`, `mig05e-matrix.md`, checkpoints e `cp28r-publication.md`.
  Alguns registros locais ainda não acompanham o checkout versionado: informar ausência,
  não inventar conteúdo nem importar outros arquivos para resolver links nesta DOC-02.

## Checkpoints históricos preservados e limites do bootstrap

- C++ PR #42 e C# PR #43 estão integrados na baseline. Preservar Meson/CMake legado,
  Roslyn, F6/F8, DAP e ProjectReference. Seleção visual C# após C21, adição real,
  AppB/LibraryA, duplicata e cancelamento foram aprovados no ambiente de origem;
  não repetir ali sem causa nova nem generalizar a homologação para outra máquina.
- MIG-02/MIG-03: backup operacional externo e núcleo declarativo não são instalador.
  Allowlist não autoriza cópia bruta; manifests não são comandos; inputs incompletos
  bloqueiam execução. Perfis eram dados inativos; previsões Kitty/Dracula/T02 são
  históricas e cedem às decisões portáteis e preferências atuais.
- MIG-04A/B/C: APIs de transação, backup seletivo, recuperação e assets foram validados
  somente no escopo de laboratório. Não certificam concorrência externa, ACL/xattrs,
  falha elétrica ou recovery geral. Preflight observa o host sem homologar uma família
  de distribuições. Projetos reais/MIG-DADOS-02 permanecem missão separada.
- MIG-05A/B: motores sintéticos e sessões privadas autenticadas não são apply geral.
  PersistentLab reabre sessões privadas autenticadas em `/tmp/mig05b-lab-*`;
  seus tickets ficam privados. Políticas de links, grafo confinado e
  hardlinks como cópias verificadas não servem para migração indiscriminada de projetos.
  O incidente de execução Neovim indevida em MIG-05A permanece registrado.
- MIG-05C/D: quatro bundles foram inspecionados/processados estaticamente; parsing,
  fonte de licença ou digest não homologam execução, notices completos ou redistribuição.
  Os quatro permanecem `resolved=false` na baseline declarativa examinada.
  Não repetir downloads existentes sem necessidade; revalidar hashes antes de reutilizar.
- MIG-05E/CP28-R/CP28-P: ownership/planejador e preservação declarativa foram aprovados;
  publicação local dos dois commits não significa push/merge ou instalação. A CLI dessa
  baseline permanece `validate`, `plan`, `preflight`; `apply`, `verify`, `resume`,
  `recover` gerais estão bloqueados e `approved_releases` permanece vazio.
- Relatos antigos de “notebook sem acesso” foram superados por observações posteriores,
  incluindo a instalação manual Pop!_OS. Isso não remove bloqueios dos manifests nem
  homologa o bootstrap produtivo. Preservar as evidências/ledgers de cada época.
- CP24/CP25/CP26 permanecem históricos; CP27 integral foi INCONCLUSIVO no alcance
  examinado por CP28-R. Não presumir conteúdo ausente nem reabrir esses lotes sem missão.

## Checkpoint vigente — Rust R01/R02 e próxima missão

- R01 (auditoria somente leitura) e R02 (baseline funcional em A/B/C) concluídas e
  aprovadas nos respectivos escopos. Instalação manual, reconciliação de stashes e
  adaptação aos terminais nativos já realizadas; não reiniciá-las.
- Baseline observada: `install/popos-2026-12-02`, HEAD `0e33ed1`, 33 entradas locais,
  staging vazio e nenhum stash listado. São fatos de R01/R02, a conferir novamente.
- R02 preservou 241 arquivos produtivos, lock/preferências, Mason e CodeLLDB. Usou
  cópia verificável, Bubblewrap e rede externa bloqueada. Analyzer efetivo: Mason;
  Rustup fornece a toolchain; CodeLLDB permanece manual/compartilhado. Clientes separados
  para raízes independentes não são duplicação no mesmo contexto.
- Cinco defeitos permanecem sem correção: fmt check virtual usa `--workspace` inválido;
  F6/F8 divergem no binário; F6 encerra terminal alheio visível; ciclo Cargo path deixa
  manifesto alterado após erro; DAP calcula caminho incorreto com target triple explícito.
- R03 é a próxima missão Rust: contexto/comandos Cargo, priorizando a composição de
  argumentos de fmt check e regressões delimitadas. R04: runner/terminal; R05: seleção
  DAP/artefatos; R06: dependências/ajuda; R07: homologação e regressões. Não antecipar
  essas correções nem iniciar R03 durante a consolidação documental.
- Reutilizar o relatório R01 desta conversa e o laboratório privado
  `~/Documentos/Neovim/r02-rust-2026-12-02-2twym92m/`: `RELATORIO-R02.txt`,
  `evidence/summary.json`, matriz e integridade. Não alterar o laboratório encerrado;
  copiar fixtures verificadas para novas missões. A validação visual nativa e o preview
  interativo do IncRename seguem pendentes; êxito automatizado não os substitui.

## Reinstalação de 2026-12-13

- A raiz local escolhida nesta reinstalação é `~/nvim/Projetos`, com configuração em
  `~/nvim/config`. Respeitar overrides explícitos e manter a separação dos outros editores.
- Disponibilizar criação de projetos sem buffer de uma linguagem, pelos menus globais e
  por `:NovoProjeto`. Preservar os geradores nativos e limitar ações de execução e
  depuração ao contexto exigido por cada linguagem.
- Ver a instalação, as fontes recuperadas e as lacunas em
  `docs/reconciliacao/2026-12-13-reinstalacao.md`. Os checkpoints anteriores são históricos.
