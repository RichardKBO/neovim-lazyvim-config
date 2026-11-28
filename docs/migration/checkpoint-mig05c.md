# Checkpoint de retomada — MIG-05C

Missão de inspeção estática concluída. PARAR; não iniciar fase seguinte automaticamente.
Conformidade de execução APROVADA. Instalação e execução reais NÃO aprovadas.

- Worktree autorizado: `~/.config/nvim-migration-bootstrap`, branch
  `feat/migration-bootstrap`, HEAD `0e33ed172bc1698f03d75da95b00e995708633c3`.
- Origem protegida: `~/.config/nvim`, `feat/guias-linguagens`, HEAD
  `27106fb77afc58bdaaf496d93e0bbc6e5d37e9b2`. Preservar 17 staged, oito unstaged,
  sete stashes, três worktrees preexistentes e preferências atuais.
- Nenhum commit/push/PR/merge, instalação, ativação, atualização, sudo ou programa
  real executado. Não houve cópia de projetos nem início de MIG-DADOS-02.
- Staging deste worktree vazio; `.gitignore` já modificado. Payload continua não
  rastreado: clone remoto sozinho não recupera a implementação nem evidências privadas.
- Novos documentos públicos: `mig05c.md` e este checkpoint. Arquivos anteriores,
  manifestos, motor, CLI, AGENTS e configurações produtivas permanecem intactos.
- Quatro downloads oficiais obtidos, tamanhos e SHA-256 iguais a dependencies.json:
  Kitty 0.49.2; Neovim 0.12.6; PlemolJP NF 3.1.0; Kotlin LSP 271.2085.0 standalone.
  Total comprimido: 584.211.768 bytes. Não baixar novamente sem necessidade.
- 20 testes novos e 13 regressões direcionadas aprovados, sem skips; somente
  Python de sistema, fixtures e leitura estática de bytes. Nenhum programa de bundle.
- Neovim/fontes: parser MIG-05B compatível com os arquivos exatos, sem links.
- Kitty: um symlink interno válido. Motor bloqueado por XZ acima do teto de
  64 MiB e `lib/cacert.pem` rejeitado pela política de caminhos. Inspeção privada
  usou XZ limitado a 256 MiB; isso não alterou o motor.
- Fontes: quatro Console NF exatas e PostScript names confirmados; name ID 5
  `v3.1.0`, IDs 13/14 OFL 1.1. ZIP sem licença separada. Subconjunto ainda não
  promovido ao contrato; notices completos continuam pendentes.
- Kotlin: raiz `kotlin-server-271.2085.0/`, dez cabeçalhos de diretório repetidos.
  Motor rejeita duplicatas; required_files atuais também não incluem a raiz real.
  221 symlinks, todos legais internos em jbr/legal; nenhum hardlink real encontrado.
- Kotlin/JBR upstream: build 271.2085.0, produto 2027.1 EAP, Java mínimo do servidor
  25, JBR 25.0.4.1 / 25.0.4.1+1-b661.7, Linux x86_64 GNU. Hashes de product-info
  e jbr/release iguais às observações locais da MIG-05B. 250 JARs de boot presentes.
  Isso não determina JDK de compilação dos projetos nem comprova execução.
- Licenças/notices foram inventariados; Kotlin tem catálogos de 168 e 99 entradas
  e notices JBR. Completude de terceiros continua PARCIAL. Não confundir fonte
  licenciada no tag com aprovação integral do bundle. Nenhuma fonte redistribuída.
- Todos os quatro continuam `resolved=false`. CLI somente validate/plan/preflight.
  Sem downloader produtivo, instalação geral ou apply/resume/recover/verify habilitados.
- Sem evidência real do Mint/ASUS; approved_releases vazio. T02, temas, Lualine,
  lockfiles e gerenciador Kotlin planejado permanecem como antes.

## Evidências e retomada mínima

`.local/migration-evidence/mig05c-20261117T155152944704Z/` é privada, ignorada, raiz
0700. Contém downloads íntegros, preflight, snapshots antes/depois, relatórios,
políticas exatas de links, textos, auxiliares Python, logs de testes, results.json,
audit-events.json, cleanup.json e integrity.json.

Conferir `SHA256SUMS` e `payload-SHA256SUMS` e somente deltas desde este checkpoint.
Downloads fazem parte do ledger; spools descartáveis próprios foram removidos.
Falhas intermediárias do inspetor e correções estão registradas; motor original
não foi ajustado. Evidências MIG-05B e checkpoints anteriores foram preservados.
Não executar unittest discover, Neovim, Kitty, Java/JBR/LSP/DAP ou projetos reais.

Próxima proposta: revisão explícita dos bloqueios encontrados, notices e contratos,
com fixtures e autorização própria antes de mudar motor ou manifestos. Reusar
os arquivos privados somente após revalidar hash/tamanho. Não iniciar MIG-05D,
instalação produtiva, downloads adicionais ou MIG-DADOS-02 automaticamente.
