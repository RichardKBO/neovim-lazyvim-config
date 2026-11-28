# Bootstrap: arquitetura e estado do primeiro nucleo

Baseline: `origin/main` em `0e33ed172bc1698f03d75da95b00e995708633c3`, apos PR #43.
Este documento descreve preparacao integrada ao worktree, ainda sem commit.
O notebook ASUS ainda nao esta disponivel. Release do Mint XFCE, sessao,
compositor e hardware detectado permanecem desconhecidos.

## Implementado neste lote

- Validacao estrutural e cruzada de manifestos, origens, pins e perfis.
- Planejamento deterministico por modulos e linguagens, com dependencias unicas.
- Validacao de caminhos por substituicao literal de raizes, sem shell/eval.
- Saida JSON em stdout, sem logs em disco, probes de ferramentas ou downloads.
- Recusa explicita de apply, verify, resume e recover: essas operacoes nao existem.

```sh
bash bootstrap/bootstrap.sh validate
bash bootstrap/bootstrap.sh plan --profile asus-mint-xfce --languages csharp,cpp --dry-run
```

Codigos: 0 = validacao aprovada; 2 = entrada/manifesto invalido;
3 = plano gerado com pendencias; 4 = operacao nao implementada.
`validate` aprova os contratos de dados; nao comprova integridade de artefatos,
instalacao, capacidade de execucao ou funcionamento de LSP/DAP.
O plano e sempre sem efeitos, inclusive sem `--dry-run`.

## Dados versionados e autoria

`dependencies.json` identifica versao, origem, arquitetura, proprietario,
dependencias, instalacao, verificacao, recuperacao e pendencias por ferramenta.
Recibos Mason sao evidencia de inventario; nao selam dependencias transitivas.
Versoes desconhecidas e checksums nao obtidos permanecem explicitamente pendentes.
Pacotes APT precisam de release e versoes de pacote aprovadas, distintas da
versao exibida pelo executavel. Nao selecionar latest, stable ou ranges.

`plugin-sources.json` cobre cada entrada do lazy-lock.json; o lock continua sendo
a autoridade sobre os commits. Plugins desabilitados continuam documentados.
O bootstrap Lazy deve usar o SHA do lock, nao fazer clone da branch stable.
Roslyn deve manter tanto RichardKBO/roslyn.nvim quanto o pin
`d75930cc63bd5e3fb0cc9961965351e554e772f5`.

`config-files.json` e uma allowlist, nao autorizacao para copiar arquivos brutos.
Shell/mise exigem blocos revisados sem segredos. Templates so serao publicados
apos revisao. Fontconfig e opcional: fonts.conf nao foi encontrado no checkpoint
MIG-02. Autenticacao, caches, sessoes e bancos nao integram o bootstrap.

## Contrato futuro dos modulos

Todos receberao manifesto, perfil, selecao, caminhos e checkpoint; retornarao
estado, evidencias curtas e mudancas pertencentes a execucao. Estes contratos
ainda nao significam executores implementados.

| Modulo | Pre-requisitos | Sucesso futuro |
|---|---|---|
| preflight | nenhum | detectar ambiente real e bloquear incompatibilidades |
| backup | preflight | captura verificavel com ensaio de restauracao |
| base | backup | dependencias compartilhadas verificadas |
| kitty-fonts | base | versao, fonte, launcher e configuracao correta |
| neovim | base | Neovim/plugins nos pins aprovados |
| preferences | kitty-fonts, neovim | aplicar perfil sem sobrescrita silenciosa |
| toolchains | base | versoes e caminhos selecionados comprovados |
| languages | neovim, toolchains | ferramentas especificas e integracao |
| debug-tools | languages | adaptadores e executor C# reconstruido |
| validation | preferences, debug-tools | homologacao com evidencia por cenario |
| recovery | preflight e registro da execucao | restaurar somente mudancas proprias |

O orquestrador planejara dependencias; instalacoes/builds pesados serao sequenciais.
Mason sera dono apenas de seus pacotes. CodeLLDB, Kotlin LSP e Muon permanecem
externos. Node/Ruby sao selecionados via mise; Python de sistema e a baseline
observada, e Python mise 3.14.8 fica opt-in. Clangd precisa de verificacao explicita
do executavel usado dentro do Neovim. Nenhuma alternativa sera removida automaticamente.

## Paths e perfis

Ferramentas futuras: `${XDG_DATA_HOME}/nvim-bootstrap/tools/<nome>/<versao>`;
estado: `${XDG_STATE_HOME}/nvim-bootstrap`; launchers: `${HOME}/.local/bin`.
As raizes XDG ausentes usarao os defaults derivados de HOME.
Nao exigir /home/richard, /mnt/Dados, /opt/nvim-0.12.6 ou /usr/local/go.
Manter launcher compativel cmake-4.4.4. Registrar NetCoreDbg/CodeLLDB/Muon/Kotlin
por versao; reconstruir o executor C# net10.0 das fontes versionadas.

Os perfis atuais sao dados inativos, sem leitor Lua nem modificacao de highlights.
Desktop legacy: T02 ligada; ausencia de perfil devera preservar o comportamento
atual. ASUS: opacity Kitty 0.70, bubbles_lego, PlemolJP, T02 explicitamente desligada,
blur 0 e nenhuma cor transparente adicional. Tema Dracula somente se nao existir
preferencia anterior. A transparencia propria de temas exige homologacao separada.

## Git, backup e recuperacao

Publicar a fidelidade local em etapa propria: temas/seletor/Lualine/T02 e somente
os deltas necessarios do lock. Guias e ajustes C++ sem aceite identificado nao
serao importados automaticamente. O C# PR #43 ja esta na baseline.
AGENTS.md corrige o estado historico sem repetir auditorias da origem.

O backup MIG-02 foi operacional e externo ao repositorio: nao e uma implementacao
do futuro modulo backup. Inclui indice, patches staged/unstaged, arquivos relevantes,
refs/objetos/reflogs e sete stashes, tres worktrees e preferencias permitidas.
Credenciais, .git/config bruto e hooks ficam excluidos. Um bundle sozinho nao basta.
Restaurar em layout isolado e reescrever ponteiros de worktrees antes de reutiliza-los.

Futuro apply exigira checkpoints, diario de mudancas, hashes antes/depois e escrita
atomica com destino exclusivo. Falhas interromperao dependentes. Retomada devera
revalidar o estado real. Recovery preservara edicoes posteriores do usuario e nao
removera pacotes compartilhados automaticamente. Nenhuma dessas acoes roda neste nucleo.

Proximos lotes: estado/backup/recovery; adaptador Mint e instaladores controlados;
publicacao da fidelidade/perfil; toolchains e linguagens; homologacao real ASUS.
Nenhum commit, push ou PR esta autorizado neste lote.

## Atualizacao MIG-04A

As afirmacoes acima registram o nucleo MIG-03. O complemento
[mig04a.md](mig04a.md) descreve as bibliotecas de arquivos regulares e seus testes
isolados. A CLI e os manifestos continuam sem execucao de instaladores; nao
confundir essas bibliotecas com apply/resume/recover gerais implementados.

## Atualizacao MIG-04B

[mig04b.md](mig04b.md) registra a integracao de planos de arquivos, as precondicoes
adicionais e o preflight somente de leitura. A CLI agora dispoe de validate, plan
e preflight; comandos gerais de execucao continuam bloqueados. As evidencias
historicas acima nao representam instalacao ou homologacao do ASUS.

## Atualização MIG-04C

[mig04c.md](mig04c.md) registra assets, perfis e planos concretos com aplicação
restrita a HOME/XDG descartáveis. Substitui a previsão histórica de Dracula como
fallback: o tema agora permanece dinâmico, sem escolha inicial obrigatória. Leitor
Lua e gate T02 existem como assets de laboratório; a configuração ativa não muda.
Workspaces não geram projetos; project-migration permanece separado. A CLI geral
continua somente de leitura e nenhum instalador foi implementado neste lote.
