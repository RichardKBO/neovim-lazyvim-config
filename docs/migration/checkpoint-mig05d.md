# Checkpoint de retomada — MIG-05D

Motor e quatro processamentos estáticos APROVADOS. PARAR; não iniciar outra etapa.
Não há autorização para instalar ou executar componentes reais.

- Worktree `~/.config/nvim-migration-bootstrap`, `feat/migration-bootstrap`,
  HEAD `0e33ed172bc1698f03d75da95b00e995708633c3`. Sem commit/push/PR/merge.
- Origem `~/.config/nvim`, `feat/guias-linguagens`, HEAD
  `27106fb77afc58bdaaf496d93e0bbc6e5d37e9b2`: 17 staged, oito unstaged,
  sete stashes e três worktrees preexistentes preservados. Conferir somente deltas.
- Worktree sem staging novo, `.gitignore` já modificado. Payload continua não
  rastreado; clone remoto sozinho não recupera implementação/evidências privadas.
- Nova política imutável em `archive_policy.py`; dados em dependencies.json.
  Defaults globais e filesystem.py não foram alterados; sem interpretação de comandos.
- Kitty 0.49.2: XZ completo passou com teto específico de 72 MiB (default 64,
  teto duro de configuração 128). `lib/cacert.pem` é exceção somente regular,
  188.900 bytes, 0644, SHA-256 a41b5d356aea97a529fe27e0f7316d2f9d946d75927476cf9cf1b90637d00505.
  Pais confinados por fd/O_NOFOLLOW; não há liberação global de PEM/chaves/links.
- Kotlin LSP 271.2085.0: strip explícito de kotlin-server-271.2085.0; dez headers
  de diretórios vazios equivalentes aceitos sob opt-in. Mudanças de owner, modo,
  PAX, tipo ou grafia ambígua bloqueiam; arquivos regulares duplicados rejeitados.
  Os 221 symlinks legais foram preservados no grafo normalizado. Launcher
  intellij-server e JBR 25.0.4.1 / 25.0.4.1+1-b661.7 intactos, sem execução.
- Quatro Console NF exatas agora em artifact.required_files. Arquivos, PostScript
  names, versão e hashes iguais à MIG-05C. Nenhum TTF publicado/instalado.
- Verificação documental feita com refs fixos: Neovim Apache/Vim; dependências e
  parsers têm termos próprios (Vimdoc/Query Apache-2.0, xdiff LGPL-2.1-or-later,
  unibilium LGPL-3.0-or-later). Não inferir completude pelo arquivo LICENSE raiz.
- PlemolJP OFL 1.1 exige copyright/licença; Hack inclui MIT/Bitstream, Nerd Fonts
  tem componentes próprios. Completude de notices e entrega futura continuam
  PARCIAIS/PENDENTES. Ver mig05d.md e sources.json, não simplificar tudo para OFL.
- 29 testes novos + 31 regressões = 60 métodos distintos aprovados, sem skips.
  Cinco rechecagens repetem métodos já contados. Somente fixtures Python e leitura
  estática de bytes oficiais. Retomada após SIGKILL de Python próprio foi validada
  durante CA sintético parcial. Não houve instalação/execução oficial.
- Quatro pacotes aprovados para parsing estático; todos ainda resolved=false,
  metadata-only e revisão global pendente. CLI somente validate/plan/preflight;
  apply/resume/recover/verify gerais continuam bloqueados.
- Versões, URLs, tamanhos e SHA-256 dos quatro arquivos não mudaram. Downloads da
  MIG-05C preservados e reaproveitados por cópias privadas verificadas. Não há
  download adicional de distribuição nem latest; só leituras documentais oficiais.
- Mint/ASUS real não inspecionado, approved_releases vazio. Configuração produtiva,
  T02, Lualine, shell e lockfiles não foram escritos pelo lote. tema-atual.json da
  origem apresentou variação dinâmica de hash/tamanho; preferência atual mantida,
  sem restauração. Autoria da variação INCONCLUSIVA; ver dynamic-preference.json.
  Índice/status e todos os demais arquivos estáveis preservados. Gerenciador Kotlin futuro,
  plugins/toolchains reais e MIG-DADOS-02 permanecem independentes e pendentes.

## Evidências e retomada mínima

`.local/migration-evidence/mig05d-20261117T161744181182Z/` é privada e ignorada,
raiz 0700. Contém before/after, integridade, deltas autorizados, fontes documentais,
probes, manifests normalizados, quatro resultados estáticos e logs dos testes.
Conferir SHA256SUMS e payload-SHA256SUMS, branch/HEAD e apenas deltas novos.
Evidências históricas MIG-05C permanecem íntegras; seu payload ledger registra os
hashes anteriores aos cinco arquivos autorizados da MIG-05D, sem reescrever o ledger.

Teste novo explícito, somente com HOME/XDG/TMPDIR descartáveis e Python -B:
`PYTHONPATH=tests/bootstrap /usr/bin/python3 -B -m unittest test_archive_policy -v`.
Não usar unittest discover; outras baterias históricas iniciam Neovim real.
Tickets de PersistentLab nunca pertencem a argv, logs ou Git.

Próxima proposta: fechamento dos notices e sua entrega, depois preflight real
quando houver notebook. Execução/instalação requer autorização própria. Não iniciar
fase seguinte, cópia de projetos ou MIG-DADOS-02 automaticamente.
