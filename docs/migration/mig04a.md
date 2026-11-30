# MIG-04A — transacoes locais de arquivos regulares

Checkpoint MIG-03 conferido por SHA-256, sem repetir os 39 testes anteriores.
Branch feat/migration-bootstrap, HEAD 0e33ed172bc1698f03d75da95b00e995708633c3.
Os 15 arquivos iniciais, backup MIG-02 e evidencias MIG-03 estavam intactos.
Uma preferencia pessoal ignorada mudou antes da retomada: Dracula para Takuya —
Escuro. Essa escolha foi preservada; nao foi restaurada nem usada para modificar
os perfis. Os outros oito arquivos de preferencias conferiram com o backup.

## Escopo implementado

A API interna FileTransaction implementa apply/resume/recover/inspect somente
para arquivos regulares explicitamente permitidos. Nao e o apply do bootstrap.
runner.py, planner.py e manifest.py permanecem intactos. A CLI continua limitada
a validate/plan; apply/verify/resume/recover retornam 4, inclusive com --dry-run.
Nao ha instaladores, adaptadores APT/Mason, leitura automatica de preferencias,
ativacao de perfis ou integracao com Neovim produtivo.

- filesystem.py: descritores de diretorio, O_NOFOLLOW, arquivos regulares com um
  link e mesmo usuario, limite de 32 MiB, escrita atomica e verificacao de hash/mode.
- state.py: envelope JSON com schema, revisao e SHA-256, fsync e lock exclusivo
  nao bloqueante. O checksum detecta corrupcao; nao e assinatura ou autenticacao.
- backup.py: allowlist exata id/path e blobs privados imutaveis por SHA-256.
- transaction.py: intencao e imagens antes/depois, checkpoints antes da escrita,
  verificacao apos a escrita, retomada pelo estado real e recovery reverso.

Parametros sao explicitos: raiz de arquivos, raiz privada do estado, acoes
(id, path relativo, bytes revisados e modo), allowlist e fault hook para testes.
Nao existe descoberta recursiva de arquivos. Credenciais, chaves, .git, shell
bruto e mise bruto sao rejeitados. Um nome generico na allowlist ainda exige
revisao humana: o modulo nao classifica semanticamente o conteudo de um arquivo.
Bytes nao entram no journal ou recibo; ficam somente nos blobs privados.

## Contratos de persistencia e retomada

state.json contem schema externo 1, tipo file-transaction-v1, identidade dev/inode
da raiz, run_id, plan_sha256, revisao, acoes e eventos curtos. Mudanca de plano,
raiz, schema, blobs ou metadados incompativeis bloqueia a operacao.
Estados: running, completed, interrupted, conflict, recovering, recovered.
Cada acao preserva hash/tamanho/modo anterior, hash/tamanho/modo desejado,
referencias dos blobs, fase e indicador de mudanca pertencente a execucao.

Antes de iniciar, todos os destinos sao inspecionados. Antes de recovery, todas
as imagens sao verificadas. Arquivo ja correto nao e reivindicado como mudanca.
Resume verifica novamente cada destino; se a escrita aconteceu antes de uma
interrupcao do checkpoint, reconhece o resultado sem reescrever. Se um arquivo
concluido mudou depois, bloqueia. Recovery iniciado impede voltar a apply/resume.

Recovery so restaura quando o destino ainda corresponde ao resultado registrado.
Uma criacao propria so e removida se seu hash/modo ainda conferirem. Conteudo ou
modo posterior do usuario gera conflito; outros arquivos seguros podem ser
recuperados. Nova tentativa revalida tudo. Arquivos/diretorios alheios e pacotes
compartilhados nunca sao removidos. Diretorios-pai de destinos devem preexistir.

Dry-run chama somente preview, nao cria raiz de estado, lock, blobs ou logs.
Inspect le journal/blobs/destinos sem gravar. Apply/resume idempotentes e recovery
repetido nao reescrevem arquivos ou checkpoint quando ja concluidos e corretos.

## Limites deliberados

Validado em Linux, com HOME/XDG descartaveis e um escritor cooperativo por estado.
O lock nao impede editores ou processos externos de escrever nos destinos.
A comparacao e repetida imediatamente antes do replace/unlink, mas nao constitui
compare-and-swap atomico contra escritores externos nao cooperativos. Nao usar
este nucleo para alteracoes produtivas concorrentes. MIG-04B devera definir esse
contrato operacional antes de conectar executores reais.

Nao ha preservacao de ACLs/xattrs, ownership de outros usuarios, arquivos especiais,
symlinks, hardlinks ou transacoes atomicas multiarquivo. Um kill real pode deixar
um temporario irmao; nao ha varredura/limpeza automatica desses arquivos.
As interrupcoes testadas sao simuladas em checkpoints; queda de energia real e
durabilidade em diferentes filesystems ainda nao foram homologadas.
Nenhum estado/journal existente recebe upgrade automatico.

## Validacao

Testes novos: tests/bootstrap/test_transactions.py. Todas as mutacoes usam HOME/XDG
provisorios, sem Neovim produtivo, rede, instalacoes ou autenticao real. Ha fixtures
sinteticas para segredos/symlinks. Cobrem estado, backups, falhas antes/depois de
replace/restore, repeticao idempotente, conflitos, raizes incompativeis, corrupcao,
permissoes, hardlinks/FIFO, escapes, symlinks e contratos MIG-03.
As evidencias finais sao locais e ignoradas pelo Git em .local/migration-evidence/.

Proximo lote MIG-04B: contrato de planos de arquivos e ponte controlada entre
planejamento e execucao, com preflight/ownership e CLI de escopo restrito. Nao
habilitar instaladores ou aplicacao no desktop sem autorizacao especifica.
