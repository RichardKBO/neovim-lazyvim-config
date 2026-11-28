# Checkpoint de retomada — MIG-05B

Implementação APROVADA em laboratório sintético. PARAR após este checkpoint.
Não iniciar outra etapa automaticamente.

- Origem: ~/.config/nvim, feat/guias-linguagens, HEAD 27106fb77afc58bdaaf496d93e0bbc6e5d37e9b2.
- Worktree: ~/.config/nvim-migration-bootstrap, feat/migration-bootstrap, HEAD 0e33ed172bc1698f03d75da95b00e995708633c3.
- Preservar 17 staged, oito unstaged, sete stashes, referências, três worktrees preexistentes e backups. Tema dinâmico nunca deve ser restaurado automaticamente para hash antigo.
- Não há commit/push/PR. Payload de migração permanece não rastreado; clone remoto sozinho NÃO recupera essas implementações.
- MIG-05A: preservada. Seu desvio de execução Neovim continua histórico; não repetir essas regressões reais nesta linha sem autorização.
- MIG-05B: streams.py, stream_archives.py, stream_sessions.py e stream_lab.py implementam fluxo grande, grafo de links e reabertura autenticada em /tmp.
- Sessão exige ticket privado e marcador assinado; testes geram/descartam suas sessões. Sem ticket ou após limpeza/reboot de /tmp não há promessa de retomada.
- 28 novos testes + 37 regressões direcionadas aprovados, sem skips. Somente fixtures Python, incluindo SIGKILL de workers próprios; nenhum componente real executado.
- Teste 33 MiB passou sem buffering integral: pico tracemalloc 229306 bytes, não RSS.
- Kotlin exato: tag kotlin-lsp/v271.2085.0, standalone Linux x64 tar.gz, URL/tamanho/SHA resolvidos. JBR 25.0.4.1 observado no build local; precisa ser conferido no arquivo upstream antes de ativação. Versão produtiva intacta.
- Quatro contratos reais com fonte de licença conhecida e bundle ainda pendente: todos resolved=false. Nenhum binário ou fonte redistribuído.
- CLI somente validate/plan/preflight. Worker privado de laboratório não é apply/resume/recover/verify produtivo.

## Evidências

.local/migration-evidence/mig05b-20261117T142723740908Z/ contém ledgers SHA256SUMS e
payload-SHA256SUMS, before.json, metadados oficiais/checksum/HEAD, logs por cenário,
results.json, changes.json e integrity.json. Conferir hashes e apenas deltas desde
esse checkpoint; não repetir inventários nem baterias históricas integrais.

Baterias sintéticas explícitas para mudanças pertinentes:

```sh
PYTHONPATH=tests/bootstrap /usr/bin/python3 -B -m unittest test_stream_engine -v
```

Usar HOME/XDG descartáveis também no executor externo. Não usar unittest discover
indiscriminadamente: outras fases contêm testes que iniciam Neovim real.

## Bloqueios remanescentes e próxima proposta

MIG-05C: inspeção estática dos bundles reais obtidos por fluxo explicitamente
autorizado, com SHA/tamanho conferidos. Resolver notices/font names, layout,
allowlist de links e JBR do próprio arquivo; revisar hardlinks normalizados em
cópias e orçamento/limpeza de spool. Definir política real de transporte e espaço.
Nenhuma execução produtiva até autorizações específicas e preflight do Mint/ASUS real.
Não iniciar MIG-DADOS-02 nem copiar projetos como parte de instaladores.

## Prompt curto

Retome pelo docs/migration/checkpoint-mig05b.md no worktree autorizado. Confira
somente checkpoint e deltas; preserve origem, índices, referências e sete stashes.
Use fixtures Python e não execute Neovim/Kitty/JVM/LSP/DAP reais. Prepare a próxima
etapa pelas pendências registradas, sem instalação produtiva, cópia de projetos,
commit ou publicação e sem iniciar outra fase automaticamente.

Conferência final APROVADA: Git original, sete stashes, três worktrees preexistentes,
backups e metadados produtivos Kotlin preservados. Ver integrity.json. O payload
é selado por payload-SHA256SUMS; evidências por SHA256SUMS. Nenhuma fase seguinte iniciada.
