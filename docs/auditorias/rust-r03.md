# R03 Contexto e comandos Cargo

O Fmt Check passa a selecionar packages explicitamente. Um manifesto de package
verifica apenas esse package; uma raiz virtual verifica todos os membros do
workspace, inclusive os que não estão em `default-members`. Dependências path
externas ficam fora dessa seleção e podem ser verificadas em seu próprio contexto.
A implementação foi validada em laboratório isolado e aguarda revisão, commit e
integração. Runner F6, terminais, DAP e transações de dependências continuam no
estado anterior, com os defeitos registrados para R04, R05 e R06.

## Arquitetura e compatibilidade

Antes, `cargo.lua` descrevia o manifesto e o package, mas não expunha a origem da
referência ou os packages membros como contrato próprio. Suas consultas síncronas
não tinham timeout ou política explícita para rede e lockfiles. `commands.lua`
acrescentava `--workspace` a qualquer ação numa raiz virtual, inclusive `fmt`.

Agora, `cargo.lua` mantém os campos consumidos pelos módulos existentes e acrescenta
informação de contexto. `commands.argumentos` compõe argumentos sem abrir terminal;
`commands.executar` resolve o contexto e usa o terminal existente. Check, build,
test e clippy conservam a composição anterior. Fonte atual alterada é recusada
antes da consulta, sem salvar buffers automaticamente.

Runner e DAP ainda têm resolvedores próprios. A interface abaixo prepara sua
reutilização futura sem migrá-los nesta missão. Não há novo cache, seletor de
binários, resolver de artefatos ou mecanismo de transação.

## Contrato de contexto

`cargo.localizar_manifesto(referencia)` retorna `manifesto, erro, origem`.
`cargo.contexto(referencia, opcoes)` retorna `contexto, erro, consulta`.
Os primeiros retornos existentes foram preservados. Ausência ou falha retorna
`nil, mensagem`; o terceiro retorno diagnóstico existe quando uma consulta foi
iniciada. Não há fallback silencioso para outro package ou para o cwd quando uma
referência nomeada foi fornecida.

A referência aceita caminho de arquivo/diretório, número de buffer, `nil` ou `""`.
`nil`/`""` usam o buffer atual; se ele não tem nome, usam cwd. Buffer `0` significa
buffer atual. Caminhos relativos partem do cwd capturado; caminhos existentes
são normalizados pelo caminho real. Um arquivo novo pode resolver seu manifesto
ancestral sem precisar existir em disco.

| Campo | Contrato |
|---|---|
| `manifesto` | Cargo.toml mais próximo da referência, absoluto e normalizado. |
| `diretorio` | Diretório desse manifesto; usado como cwd da ação. |
| `pacote` | Objeto package nativo cujo manifest corresponde ao manifesto, ou nil na raiz virtual. |
| `membro_workspace` | Associação do package ativo a `workspace_members`. Também é true numa crate independente que é seu próprio workspace. |
| `workspace_root`, `workspace_manifesto` | Raiz e manifesto do workspace informados pelo Cargo. |
| `dados` | Metadados nativos, sem resolver dependências (`--no-deps`). |
| `referencia` | Snapshot com `arquivo`, `buffer` quando identificado, `cwd`, `origem` e `diretorio` da busca. `arquivo` também pode ser um caminho de diretório. |
| `manifesto_virtual` | true quando o manifesto de referência é a raiz sem package ativo. |
| `pacotes_workspace` | Packages identificados pelos IDs de `workspace_members`, ordenados por nome; não apenas `default-members`. |
| `targets` | Targets nativos do package ativo. Na raiz virtual é vazio; consultar os targets de cada `pacotes_workspace`. |

Os objetos nativos preservam `id`, `name`, `manifest_path`, `targets`, `kind`,
`src_path` e `required-features` conforme retornados pelo Cargo. Inventário não é
seleção: R04/R05 precisarão decidir qual target cabe à ação e ao arquivo. Caminho
de executável deve vir dos artefatos da compilação em R05, não deste inventário.

## Escopo do Fmt Check

Exemplos da composição, com argumentos entregues como lista ao terminal existente:

```text
cargo fmt --manifest-path <manifesto-package> --package <package> -- --check
cargo fmt --manifest-path <manifesto-virtual> --package <membro-1> --package <membro-2> -- --check
```

`cargo fmt --workspace` retornou 2 no Cargo 1.100.1 instalado. Substituir por
`--all` ampliaria a ação: os probes reais detectaram código desformatado em uma
dependência path externa, embora os packages selecionados estivessem formatados.
Com `--package`, a mesma dependência externa não causou falha. Por isso a raiz
virtual enumera membros explicitamente, sem usar `--all` ou `default-members`.

Um workspace com package na raiz é contexto de package: verifica esse package,
sem verificar automaticamente os outros membros. A opção do menu e os atalhos
existentes são preservados. Workspace virtual sem membros retorna mensagem de erro.

`commands.argumentos(acao, contexto, cargo)` retorna `argv, erro`. Ações existentes:
`check`, `build`, `test`, `clippy`, `fmt_check`. Para as quatro primeiras, a raiz
virtual continua acrescentando `--workspace`; contexto de package não acrescenta
esse argumento. Não foram impostos flags offline/locked a esses comandos.

## Política das consultas de metadados

`cargo.metadata(manifesto, opcoes)` retorna `dados, erro, consulta`. O padrão usa:

```text
cargo metadata --no-deps --format-version 1 --manifest-path <manifesto> --locked --offline
```

O subprocesso usa o diretório do manifesto e `RUSTUP_AUTO_INSTALL=0`. Assim, a
consulta não instala toolchain ausente, não permite atualização de Cargo.lock e
não acessa a rede por padrão. `opcoes.offline=false` retira somente `--offline`
daquela consulta explícita; continua respeitando o ambiente/configuração Cargo
do usuário e mantendo `--locked`. Não altera variáveis globais nem faz nova
tentativa automática online. Build/check/test/clippy conservam sua política normal.

Essa restrição é local à inspeção de manifests, não uma imposição offline ao uso
produtivo. Se a versão/configuração do Cargo exigir estado indisponível para a
consulta, o chamador recebe o erro; resolver dependências é uma operação separada.
No teste com Cargo 1.100.1, `--no-deps --locked --offline` descreveu um manifesto
com dependência de registry sem cache e sem criar Cargo.lock. Não comprovou que
aquela dependência estivesse disponível ou que o projeto pudesse compilar.
A consulta também não certifica que Cargo.lock esteja atualizado: `--no-deps`
não resolve o grafo de dependências.

O timeout padrão é 2000 ms. `timeout_ms` aceita inteiros de 1 a 10000 ms para uma
chamada explícita. `vim.system`/`wait` encerra o processo ao atingir o limite;
retorno 124 é identificado como timeout. Falhas de spawn, saída não zero,
JSON inválido e estrutura mínima inválida retornam erro, sem escolher contexto
alternativo. `consulta` registra argumentos, limite, política offline, código e
sinal quando disponíveis; `tipo` discrimina falhas após iniciar a consulta.

A API continua síncrona: pode bloquear a UI durante a consulta até seu limite,
com o tempo de finalização do processo. No Neovim 0.12.6, `wait` pode aguardar
outro intervalo após SIGKILL para colher o resultado; ausência de resultado também
retorna erro. Timeout limita o bloqueio; não torna a
consulta assíncrona. Não há retry ou regeneração automática de lockfile.

Esses controles não substituem sandbox nem tornam todo comando Cargo livre de
efeitos. Cargo/configuração/toolchain podem acessar caches e arquivos de estado;
configs e ambiente também influenciam suas decisões. O modo online explícito pode
acessar rede/caches. Os testes compararam fontes/manifests/locks e executaram com
produção somente leitura e rede externa bloqueada. Runner, DAP e o resolvedor do
LSP não passam a usar essa política até uma migração própria.

## Validação e utilização dos testes

A/B/C são cópias verificadas das fixtures R02. C recebeu uma dependência externa
local para testar o alcance da formatação. As duas variantes de workspace foram
preservadas: raiz virtual e raiz com package. A R02 original não foi alterada.

- `tests/rust/r03.lua`: unidades com Cargo e terminal simulados, cobrindo argumentos,
  validação, falhas, timeout, ausência de ferramenta, referência e fonte não salva.
- `tests/rust/r03-real.lua`: Cargo real, escopos de formatação, membros não padrão,
  dependências externas, recuperação após código desformatado, cwd/buffers/symlinks,
  locks e regressões check/build/test/clippy. O caso de latência usa um subprocesso
  substituto; comprova timeout real, sem atribuir essa latência ao Cargo instalado.
- `tests/rust/prepare.py`: gera fixtures autônomas equivalentes em diretório novo,
  usando apenas dependências locais e ferramentas instaladas. Permite repetir a
  suite sem acesso ao laboratório privado R02; também foi validado nesse cenário.
- Smoke da configuração efetiva: três ações reais do menu/executor, com seleção
  programática, fontes candidatos sobrepostas e terminais reais. Isso não aprova
  aparência/foco por inspeção humana no COSMIC.

Os testes recebem `R03_REPO`, `R03_FIXTURES` e `R03_RESULT`; o teste real recebe
`R03_SLOW_CARGO`, um substituto isolado que executa sleep. `R03_CASE` filtra por
nome para repetição focalizada. Não executá-los contra projetos pessoais.
Iniciar o Neovim com `--headless -u NONE -i NONE -n --noplugin -l <teste>` dentro de
Bubblewrap, com HOME/XDG/CARGO_HOME próprios, rede externa bloqueada e ferramentas
somente leitura. Para preparar uma fixture nova, executar nesse mesmo isolamento:

```text
python3 -I -B tests/rust/prepare.py --dest <diretorio-absoluto-novo> --cargo <cargo-instalado>
```

Apontar `R03_FIXTURES` para esse diretório e `R03_SLOW_CARGO` para seu arquivo
`slow-cargo`. O preparador não sobrescreve destinos existentes. Relatórios privados
anteriores não são requisito para um clone do repositório.
