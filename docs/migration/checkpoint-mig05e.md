# Checkpoint de retomada — MIG-05E

Reconciliação declarativa APROVADA. PARAR; não iniciar instalação ou próxima etapa.

- Worktree `~/.config/nvim-migration-bootstrap`, branch `feat/migration-bootstrap`,
  HEAD `0e33ed172bc1698f03d75da95b00e995708633c3`. Sem commit/push/PR/merge.
- Origem `~/.config/nvim`, `feat/guias-linguagens`, HEAD
  `27106fb77afc58bdaaf496d93e0bbc6e5d37e9b2`: preservar 17 staged, oito unstaged,
  sete stashes, três worktrees preexistentes e preferências atuais.
- Payload continua não rastreado, staging vazio, `.gitignore` já modificado.
  Clone remoto sozinho não recupera estas implementações/evidências privadas.
- Inventário permanece 88 dependências e 62 plugins. Nenhuma versão, origem,
  owner, dependência declarada, flag, digest ou contrato MIG-05D anterior mudou.
  Novos metadados são integration/management e relações dos conflitos.
- `ownership.py` fornece validação e matriz pura; planner expõe management_plan,
  sem comandos, efeitos, probes ou ativação de PATH. CLI somente validate/plan/preflight.
- 150 registros, 149 unidades únicas: seed/plugin lazy.nvim são a mesma instalação.
  Grafo conjunto coloca plugin mason.nvim antes de seus pacotes. Configurador
  mason-lspconfig não substitui o instalador Mason.
- Uma autoridade por ferramenta; versões por referência ao dependencies.json,
  commits por referência ao lazy-lock. Não inferir executáveis Mason do plugin lock.
  Roslyn mantém RichardKBO/roslyn.nvim e d75930cc63bd5e3fb0cc9961965351e554e772f5.
- 14 contratos de gerenciadores: 12 autoridades existentes + Cargo/uv sem novas
  instalações independentes. uv não consta nas 88 entradas: versão/origem/owner
  de instalação e paths continuam pendentes. uv.lock não prova instalação.
  pipx preservado; Cargo/Gem/provider runtime não ganham versão/origem por inferência.
- 13 grupos de conflito: clangd, cmake, python, node-ruby, externos versus Mason,
  rust-analyzer, JDK/JBR, seed npm, endpoint Roslyn, seed Lazy, Mason automático,
  seleção Kotlin e inputs Tree-sitter. Todos exigem seleção/verificação explícita.
- Seis dependências e três plugins inativos mantidos. Python Mise opcional não
  foi ativado; TypeScript/TSX fixtures não autorizam criação de projetos/instalação global.
- Manual/bootstrap tem núcleo de laboratório; Lazy/Mise/npm/gem/pipx/.NET tools
  têm contratos suficientes para iniciar adaptadores com fixtures, com pendências
  de API/paths/inputs antes de uso real. APT/SDKMAN/Rustup/Swiftly/Mason/Cargo/uv
  precisam de auditoria adicional, conforme mig05e.md e matriz completa.
- 30 novos testes e 31 regressões direcionadas aprovados, 61 distintos, sem skips.
  Nenhum gerenciador, SDK, plugin, Neovim, Kitty, Kotlin, Java/JBR, LSP/DAP ou
  projeto real executado. Nenhum download, sudo, instalação ou atualização.
- MIG-05D preservada; seus bloqueios de notices/execução não foram removidos.
  Kotlin LSP segue 271.2085.0, JBR anterior, sem reinstalação/troca. Mint/ASUS ainda
  sem acesso real; approved_releases vazio. Sem migração de projetos/MIG-DADOS-02.

## Retomada mínima

Ler mig05e.md e mig05e-matrix.md, depois apenas dependências específicas. A matriz
Markdown/JSON é saída derivada, não outra autoridade de versões ou instalador.
Raízes proposal são inativas; consumer-source é endpoint do código, sem prova de
instalação. Paths nulos permanecem pendentes; não usar diretórios produtivos como fallback.

Evidência privada ignorada:
`.local/migration-evidence/mig05e-20261117T164936929727Z/`.
Conferir SHA256SUMS, payload-SHA256SUMS, integridade e somente deltas. Evidências
MIG-05D intactas; seu payload ledger conserva hashes anteriores dos três arquivos
alterados nesta missão. Não reescrever ledgers históricos para acomodar alterações.
Preferência dinâmica atual sempre prevalece sobre backups; não restaurar tema antigo.

Teste novo explícito, em HOME/XDG/TMPDIR descartáveis e Python -B:
`PYTHONPATH=tests/bootstrap /usr/bin/python3 -B -m unittest test_ownership -v`.
Não usar unittest discover: suites históricas podem iniciar Neovim real.

Próxima proposta: auditorias direcionadas e adaptadores somente com autorização
própria. Não iniciar instalações, alterações produtivas, publicação ou outra missão.
