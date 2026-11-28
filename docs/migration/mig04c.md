# MIG-04C — assets revisados e integração em laboratório

Estado: MIG-04C FECHADA no escopo de assets e laboratório após MIG-04C-FIX; instalação e homologação no ASUS PENDENTES.
Baseline Git: `0e33ed172bc1698f03d75da95b00e995708633c3`. Nenhum commit neste lote.

## Assets e planos concretos

`bootstrap/manifests/assets.json` sela 15 assets textuais com SHA-256, origem e
licença. Doze arquivos textuais, dois perfis e o XML Java já versionado compõem o catálogo.
Cada perfil gera 14 operações tipadas; não há comandos de shell em manifestos.

| Asset | Destino relativo / contrato |
|---|---|
| Kitty e include PlemolJP | XDG config, opacity 0.70, blur 0, bubbles_lego |
| Fontconfig | alias específico da fonte; não redefine monospace global |
| Clang-format Allman | HOME/.clang-format; preserva arquivo existente |
| XML Java Allman | REPO/formatters/java-allman.xml; reutiliza fonte versionada |
| PATH | snippet POSIX, adiciona HOME/.local/bin uma vez; ativação explícita |
| Workspaces | catálogo e funções Bash revisadas; sem mkdir ou geradores |
| Tema | política de preservação; nenhum tema obrigatório ou escrita em tema-atual.json |
| Perfis | ASUS ou desktop legado; seleção explícita, somente no laboratório neste lote |
| Leitor Lua e gate T02 | assets destinados ao clone; não modificam o hook do worktree |

Os assets são texto autorado/revisado do projeto (Apache-2.0). Não são cópias brutas
de .bashrc, .profile ou arquivos pessoais. `validate` também verifica os bytes dos
assets locais. Metadados externos não autorizam downloads.

PlemolJP: origem oficial yuru7/PlemolJP, fontes sob SIL OFL 1.1; manifesto registra
a referência da licença. O binário permanece BLOQUEADO: faltam release exata
Console NF, checksum do arquivo, licenças/notices incluídos e confirmação dos quatro
nomes PostScript. Nenhum arquivo de fonte foi redistribuído. Artefatos de Kitty,
Neovim e toolchains continuam sujeitos aos bloqueios dos manifestos anteriores.

## Perfis visuais e limites

ASUS: Kitty opacity 0.70, blur 0, NVIM_STATUSLINE_STYLE=bubbles_lego, fonte PlemolJP,
T02 false. Desktop: T02 true. Ausência de perfil conserva o comportamento legado;
perfil inválido falha explicitamente. Não há inferência automática da máquina.

A política única é o asset config.transparency, idêntico em bytes ao módulo T02
aprovado na origem. O hook contém somente o gate explícito e chama setup().
O hook antigo de Kitty vira marcador inerte, reversível, evitando política concorrente.
Os planos exigem hash/tamanho/modo 0644 da main ou do hook T02 aprovado; para
o hook Kitty também aceitam ausência revisada. Qualquer outra versão bloqueia.
Nenhum arquivo original é substituído. O plano opera somente na API de laboratório.
Um perfil preexistente incompatível também bloqueia seus dependentes.
O recovery restaura o hook anterior e remove somente arquivos criados pela execução.

Nenhum hook Lua, tema, Lualine, catálogo, lockfile ou tema-atual.json produtivo foi
alterado. A T02 aprovada, seu hook, teste e documentação ainda não estão integrados à main
de referência; o manifesto registra seus hashes/procedência revisada. Lualine,
catálogo de temas e demais deltas visuais locais exigem integração separada.
O gate foi exercitado com Neovim real headless e configuração isolada. Isso não
homologa renderização, fontes, compositor ou transparência visual no ASUS. Temas
que desenham seus próprios fundos continuam exigindo validação visual específica.
Transparência da janela Kitty não implica transparência de todas as células/apps.

## Workspaces e projetos

16 atalhos: cpp-nvim, python-nvim, java-nvim, ruby-nvim, rust-nvim, go-nvim,
kotlin-nvim, cs-nvim, php-nvim, swift-nvim, ts-nvim, html-nvim, css-nvim, sql-nvim,
nvim-sqlite e nvim-mysql. Raízes por HOME e variáveis NVIM_*_ROOT, incluindo
Projetos, RiderProjects, CLionProjects, Laboratorios e SQL. Caminhos com espaços
são literais; o shell não interpreta o catálogo como código.

Os atalhos só abrem diretórios existentes. Mudam o cwd do shell chamador e
executam nvim . sem encaminhar argumentos, reproduzindo as funções revisadas da
origem, inclusive quando o Neovim falha. Preservam exercícios e não criam projetos
iniciais. SQL mantém Projetos/SQL, SQLite e MySQL: NVIM_SQL_ROOT permite mapear
a antiga raiz do volume para o ASUS; o default portátil é HOME/Projetos/SQL,
sem exigir o volume da origem ou executar transferência de dados. Os testes com stub comprovam os destinos dos 16 comandos; a abertura de
projetos reais restaurados fica para homologação. Helpers SQL que controlam serviços
ou executam bancos não foram importados automaticamente. Ativação dos snippets no
shell e navegador completo de projetos permanecem pendentes.

MIG-DADOS-02 é independente: todos os projetos, exercícios, históricos Git e dados
relevantes serão preservados por fluxo privado próprio. Os aproximadamente 4,59 GB
inventariados não foram copiados, compactados ou transferidos neste lote.
Templates iniciais serão opcionais, após toolchains e solicitação explícita.

## Integração transacional

O plano vincula o hash da configuração resolvida por perfil. O adapter verifica
novamente o plano público, a allowlist, SHA dos assets, raízes, políticas, dependências
e precondições. Há três hashes distintos: config_sha256 vincula a configuração resolvida;
PreparedFiles.plan_sha256 identifica o plano declarativo completo; o journal
FileTransaction.plan_sha256 registra SHA-256 das ações materializadas (id, destino,
hash/tamanho/modo finais e precondições), não o hash da configuração nem do plano.
A retomada revalida essas ações, backups e identidade do destino. `file.ensure` preserva destinos diferentes; `file.replace`
exige baseline explicitamente revisada. Dependentes incompatíveis bloqueiam o lote.

Backups SHA-256 precedem alterações. Revalidação ocorre antes da escrita.
Segunda aplicação satisfeita não cria journal nem altera arquivos/checkpoints.
Retomada usa o plano original; não reconstrói uma autorização a partir do disco
parcialmente modificado. Recovery mantém edições posteriores e registra conflitos.
Symlinks, escapes e arquivos especiais são rejeitados pelas APIs de arquivos.

Os limites MIG-04A/B permanecem: um escritor cooperativo, sem CAS com editores
externos, ACL/xattrs ou queda física de energia homologada. Somente arquivos
regulares, raízes confinadas ao HOME e pais previamente existentes. O laboratório
prepara diretórios de fixture; isso não implementa criação produtiva de diretórios.

## Execução e evidências

CLI produtiva somente de leitura:

```sh
bash bootstrap/bootstrap.sh validate
bash bootstrap/bootstrap.sh plan --profile asus-mint-xfce --dry-run
bash bootstrap/bootstrap.sh preflight --profile asus-mint-xfce --dry-run
```

apply, verify, resume e recover gerais continuam bloqueados. Plano global mantém
executable=false e effects=[]; seleção do perfil não o ativa na máquina.
Harness separado, sem argumento para HOME produtivo:

```sh
/usr/bin/python3 -I -B bootstrap/lab.py --scenario all
```

Ele cria seu próprio HOME/XDG em /tmp, simula Linux Mint 22.3 e aprova essa release
somente na fixture. A política produtiva approved_releases continua vazia. Cenários:
limpo, preexistente, interrupção/retomada, conflito, legado e plataforma rejeitada.
Logs por cenário e hashes do payload ficam em .local/migration-evidence/, ignorados.

A bateria nova cobre seleção/hash/assets, aplicação, idempotência, interrupção após
escrita sem repetição, backup/recovery, edições posteriores, destinos existentes,
spaces/symlinks/escapes, atalhos, fontes textuais/Allman, assets incompletos e host
rejeitado. Regressões anteriores são direcionadas, sem repetir toda MIG-04A/B.
A bateria histórica usou três testes de Neovim real isolado; o fechamento FIX
ampliou a validação abaixo. Os atalhos usam stub, sem LSP/DAP produtivo.

## Próximo lote

`module-readiness.json` registra o estado e os bloqueios por módulo. MIG-05 deve
preparar instaladores por versão e ownership, integridade/licenças dos artefatos,
provisionamento seguro de diretórios e ativação revisada dos snippets. Não remover
bloqueios de plataforma nem executar instalação até conhecer/aprovar o destino real.

O gerenciador Kotlin LSP é apenas PLANEJADO: versão inicial 271.2085.0, launcher
real incluindo intellij-server, checksum, licença, JDK/JBR, consulta explícita de
atualizações, seleção ativa controlada e rollback após LSP/DAP. O scanner legado
que escolhe maior versão não basta para rollback. Nenhuma atualização neste lote.

## Evidências históricas anteriores à auditoria de fechamento

APROVADO: 26 testes novos + 24 regressões direcionadas; seis cenários CLI do
harness também aprovados. Sem skips nos três testes de Neovim real isolado.
Análise estática: 10 JSON, 19 Python e 3 scripts shell válidos; sem pycache.
O Git original preserva 17 staged, 8 unstaged e sete stashes; três worktrees
preexistentes conservam HEAD, índices, conteúdo e modos. Backup MIG-02 e evidências
MIG-04B foram novamente conferidos pelos seus ledgers SHA-256.

Evidências ignoradas desta execução:
`.local/migration-evidence/mig04c-20261116T232404563820Z/`.
`results.json` e logs separam os cenários; `integrity.json` registra preservação;
`changes.json` enumera todos os arquivos criados/alterados desde MIG-04B.
`payload-SHA256SUMS` sela a implementação e `SHA256SUMS` sela as evidências.

## MIG-04C-FIX — fechamento de fidelidade

A auditoria final anterior impediu o fechamento por três diferenças reais. Elas
foram corrigidas somente nos assets, planos, laboratório e documentação:

- T02: config.transparency é cópia revisada e byte a byte da política aprovada,
  com origem, hash do hook, teste e documento registrados no catálogo. O gate
  decide ativação só pelo perfil; NVIM_STATUSLINE_STYLE conserva exclusivamente
  o tratamento de atributos de statusline já aprovado.
- Não há duas políticas: o hook Kitty antigo fica inerte no plano de laboratório.
  É substituído somente com fingerprint exato da baseline ou ausência revisada,
  e o recovery restaura seu conteúdo anterior quando não houver edição posterior.
- As alternativas expected_alternatives são fingerprints explícitos, limitados e
  revisados. Não aceitam curingas, comandos, duplicatas ou alternativas em ensure.
  Apenas a ausência explicitamente declarada autoriza criar o marcador inerte.
  O adapter captura a precondição efetiva; a transação a revalida antes de escrever.
- Atalhos: os 16 nomes, diretórios relativos, cwd do chamador, comando nvim . e
  tratamento de argumentos/falha do editor reproduzem as funções da origem.
  SQL pode usar NVIM_SQL_ROOT para a raiz restaurada; default HOME/Projetos/SQL.
- Journal: o hash das ações materializadas é distinto dos hashes do plano
  declarativo e da configuração, conforme contrato documentado acima.

APROVADO: 13 testes novos direcionados, 21 regressões selecionadas e dois cenários
do entrypoint de laboratório (clean e legacy). Não foram repetidas as baterias
MIG-03/04A/04B integrais. A matriz real de Neovim cobre ASUS/legado/ausência de
perfil com e sem bubbles_lego; o teste T02 aprovado foi reutilizado em dois estilos,
cobrindo atributos, links, eventos, sobrescrita tardia e idempotência de highlights.
Também passaram layouts preexistentes aprovados, conflito de módulo e dos dois
hooks, revalidação, backup/recovery, cwd dos 16 atalhos, SQL, espaços, fontes
bloqueadas, hashes e bloqueio dos comandos gerais da CLI.

Git original: 17 staged, 8 unstaged, sete stashes, índices, referências, modos e
conteúdos preservados em três worktrees preexistentes. Fontes T02, Kitty e Allman
não mudaram. A preferência dinâmica tema-atual.json apresentou hash diferente
durante a sessão: nenhum comando do lote escreveu nesse caminho, e a seleção
observada foi preservada sem restaurar o valor histórico. A observação consta
em integrity.json. Ledgers MIG-02, MIG-04B e MIG-04C anterior permanecem íntegros.
Evidências FIX ignoradas:
`.local/migration-evidence/mig04c-fix-20261116T235113224571Z/`.

Limites: nenhuma instalação, ativação produtiva, commit ou publicação. Arquivos
pessoais diferentes, inclusive com modos não revisados, continuam bloqueados ou
preservados. Integração à main dos deltas visuais locais além da T02, artefatos
binários/fontes, versão real do Mint e homologação visual no ASUS continuam
PENDENTES. Esses limites não reabrem as três correções de fidelidade concluídas.
MIG-05 não foi iniciada; MIG-DADOS-02 segue independente, sem cópias de projetos.
