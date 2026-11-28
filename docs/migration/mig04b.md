# MIG-04B — planejador tipado e preflight somente de leitura

Checkpoint MIG-04A verificado pelos hashes dos 21 arquivos e das evidencias.
Branch feat/migration-bootstrap, baseline 0e33ed172bc1698f03d75da95b00e995708633c3.
Nenhuma instalacao, ativacao de perfil ou alteracao da configuracao original.

## Interfaces disponiveis

A CLI anuncia somente validate, plan e preflight. Comandos gerais apply, verify,
resume e recover continuam bloqueados com codigo 4. --dry-run nao cria arquivos,
locks ou logs. Plan nao chama preflight implicitamente. Os perfis sao dados;
--profile asus-mint-xfce em preflight apenas identifica o perfil solicitado.

```sh
bash bootstrap/bootstrap.sh validate
bash bootstrap/bootstrap.sh plan --profile asus-mint-xfce --languages csharp,cpp --dry-run
bash bootstrap/bootstrap.sh preflight --dry-run
```

Codigos: 0 = contrato valido/diagnostico de release aprovada; 2 = entrada invalida;
3 = plano com pendencias ou host nao aprovado; 4 = operacao geral bloqueada.
Diagnostico nao certifica producao nem autoriza instalacao.

## Plano declarativo e adaptador de arquivos

config-files.json pode declarar uma lista operations; ausencia equivale a lista
vazia. A baseline atual nao ganhou templates nem operacoes de configuracao ativa.
Cada operacao tem id, kind, config_id, asset_id, sha256, mode e depends_on.
Tipos permitidos: file.ensure e file.replace. Campos de comandos, tipos desconhecidos,
IDs duplicados, dependencias ausentes/ciclicas e destinos duplicados sao rejeitados.
Modes aceitos para os novos templates: 0600 ou 0644, sem executabilidade.

file.ensure preserva arquivos preexistentes diferentes. Se ja correspondem ao
conteudo/modo desejados, marca satisfied; se ausentes, ready. Uma dependencia
preservada sem corresponder ao template bloqueia seus consumidores. file.replace
exige politica template-after-review, reviewed explicito e fingerprint anterior.
Configuracoes reviewed-blocks-only, como shell/mise brutos, continuam bloqueadas.

planner.build_plan acrescenta file_plan com metadados tipados, hash da configuracao
e selecao do modulo preferences. Nao publica bytes de assets ou le destinos.
prepare_planned_files verifica esse vinculo antes de preparar o plano. Assets sao
bytes ja revisados, fornecidos explicitamente pela API; nao ha descoberta/leitura
automatica de arquivos-fonte ou leitura de credenciais.

prepare_files normaliza raizes explicitas, exige confinamento ao anchor HOME,
valida allowlist, pais preexistentes e destinos por SafeRoot/O_NOFOLLOW. Aponta
preexistencia sem mutacao. Nenhuma raiz de estado e criada nessa preparacao.
XDG/REPO fora de HOME sao recusados; transacoes multi-anchor ficam para outra fase.
Aliases que resultam no mesmo destino sao rejeitados.

PreparedFiles.transaction e uma API interna, exercitada somente em laboratorios.
Retorna None quando tudo ja esta satisfeito/preservado sem mudanca; bloqueia plano
com conflito. Arquivos satisfeitos necessarios ao lote entram como guards nao
reivindicados, de forma que sejam revalidados antes da primeira escrita.

FileTransaction ganhou precondicao expected opcional por acao. Ela integra o hash
da intencao e e verificada antes de backups/escritas e novamente ao capturar a
imagem anterior. APIs e estados MIG-04A sem expected mantem o contrato anterior.
Resume usa a intencao original vinculada, revalida o estado real e nao repete
escritas ja concluidas. Recompilar apos uma interrupcao nao substitui a intencao
persistida; essa descoberta/orquestracao geral permanece fora da CLI.

## Preflight Linux Mint

Observa exclusivamente o host atual. Nao infere notebook, hardware ASUS, suporte
a blur ou compositor. Le somente os campos ID, ID_LIKE e VERSION_ID de os-release,
sem executar shell; consulta arquitetura, interpretador em uso e disponibilidade
do Python de sistema, sem executar outro interpretador.

Consulta apenas HOME, quatro raizes XDG, PATH e tres variaveis de desktop/sessao;
nao copia o ambiente completo. Valores invalidos nao sao repetidos no diagnostico.
XDG ausente usa default derivado de HOME valido. Reporta observed, not_detected,
invalid ou not_applicable, com origem de valores derivados quando pertinente.

Procura metadados dos comandos git/curl/tar/unzip/rg/fd/fdfind/python3 no PATH, sem
executa-los. Ignora segmentos relativos/vazios e deduplica aliases para o mesmo
executavel. Reporta candidatos concorrentes. Espaco livre vem de statvfs no
ancestral existente mais proximo; nao cria diretorios. Nao coleta tokens, auth,
historicos, lista de pacotes, versoes via subprocessos ou logs de aplicativos.

Somente ID exato linuxmint, arquitetura suportada e release explicitamente aprovada
podem receber supported_diagnostic. ID_LIKE ubuntu/debian nao basta. A politica
versionada continua com approved_releases vazio, pois o ASUS ainda nao chegou.
Fixtures de releases aprovadas sao simulacoes, nao aprovacoes do notebook.
production_qualified e installations_allowed permanecem false em todos os casos.

## Validacao e publicacao

55 testes novos: 27 planos/ponte, 21 preflight e 7 CLI/ignores; mais 12 regressoes
direcionadas MIG-03/MIG-04A. Mutacoes somente com HOME/XDG descartaveis. Baterias
historicas integrais nao foram repetidas. Cenarios incluem falhas parciais,
resume/recovery, preservacao, idempotencia, escapes/symlinks e comandos bloqueados.

.local e *.log ja eram ignorados. .gitignore agora explicita evidencias/estado em
.local, .migration-state e bootstrap/private. Nao publicar blobs, journals, logs ou
dados privados. Isso protege git add normal; nao e uma barreira contra git add -f.
As evidencias persistem somente em .local/migration-evidence/ e nao sao versionadas.

Limites MIG-04A continuam: um escritor cooperativo, sem CAS contra editores externos,
sem ACL/xattrs, arquivos especiais, symlinks/hardlinks ou queda real de energia
homologada. A preparacao valida precondicoes, mas nao elimina corridas externas
entre checagem e replace/unlink. Nao ha suporte produtivo certificado.

MIG-04C proposto: especificar assets/configuracoes revisados e seus planos concretos,
validar um percurso completo em laboratorio e preparar aprovacoes de adaptadores
por release. Instaladores e aplicacao produtiva permanecem fora do escopo.
