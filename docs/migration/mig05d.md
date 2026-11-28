# MIG-05D — compatibilidade segura dos bundles oficiais

APROVADO no escopo do motor de laboratório e processamento estático dos quatro
arquivos exatos da MIG-05C. **Não autoriza instalação nem execução real.**
Todos continuam `resolved=false`, `license_status=metadata-only` e com revisão
global pendente. CLI produtiva continua `validate`, `plan`, `preflight`.

Worktree `~/.config/nvim-migration-bootstrap`, branch `feat/migration-bootstrap`,
HEAD `0e33ed172bc1698f03d75da95b00e995708633c3`. Sem commit, push, PR ou merge.
Nenhum software instalado/atualizado; nenhum Neovim, Kitty, Kotlin, Java/JBR,
LSP, DAP ou projeto real foi iniciado. Nenhuma fonte foi instalada ou posta no Git.

## Implementação e limites

`archive_policy.py` define política imutável, declarativa e validada. A autoridade
continua em `dependencies.json`; não há manifesto concorrente de versões/digests.
A política entra no descritor e em seu hash, receipt e journal de laboratório.
Mudar política durante retomada bloqueia, mesmo que a versão textual não mude.
Sem política, o resumo do descritor e o manifesto mantêm o formato anterior.

`stream_archives.py` aplica a transformação após validar cada caminho de origem;
`stream_sessions.py` e `streams.py` verificam os arquivos excepcionais no staging,
retomada e inventário. `filesystem.py`, transações de configurações e seus filtros
globais não foram alterados. Planejamento apenas mostra dados da política, sem efeitos.

Não foram elevados os limites gerais de `StreamLimits`: arquivo 1 GiB, container
4 GiB, payload 2 GiB, membro 512 MiB, 10.000 nós e razão 200 continuam os padrões.
Headers repetidos também consomem orçamento de membros; duplicatas não permitem
processamento ilimitado. Nenhum comando é interpretado a partir de manifestos.

## Kitty — bloqueios estáticos corrigidos

Sondagem do início do XZ íntegro: teto de 64 MiB falhou; 65, 72, 80, 96 e 128 MiB
permitiram iniciar o decodificador. Isso não mede RSS nem o mínimo para todos os
blocos do arquivo. O processamento **completo** passou com **72 MiB**, escolhido
somente para este artefato, sem elevar o padrão de 64 MiB. A configuração tem teto
duro de 128 MiB, tipos estritos e é recusada fora de XZ quando difere do padrão.

Exceção de arquivo regular, exclusivamente:

- caminho `lib/cacert.pem`, tamanho 188.900 bytes e modo 0644;
- SHA-256 `a41b5d356aea97a529fe27e0f7316d2f9d946d75927476cf9cf1b90637d00505`;
- conteúdo e metadados conferidos antes de materialização sintética/publicação;
- 121 pares BEGIN/END CERTIFICATE; nenhuma marca PRIVATE KEY observada na leitura.
  Isso não constitui auditoria criptográfica ou aprovação do trust store.

`PublicMemberRoot` permite somente esse leaf regular em caminhos completos da
operação. Pais passam pelo tokenizer original e são abertos por fds com
`O_DIRECTORY|O_NOFOLLOW`; o leitor exige arquivo regular próprio, sem hardlink.
O writer mantém criação exclusiva e hash/tamanho finais. Não há exceção genérica
para `.pem`, chaves, diretórios ou symlinks. `SafeRoot` comum continua rejeitando
`lib/cacert.pem`. Edições posteriores permanecem conflitos, não são sobrescritas.

O único symlink aprovado continua `lib/libslang-compiler.so` para
`libslang-compiler.so.0.0.0.0`, com validação integral do grafo. Não se autorizam
novos caminhos/links por extensão ou padrão. O arquivo comprimido continua fixado
por URL, versão, tamanho e SHA-256 anteriores.

## Kotlin — transformação explícita e diretórios equivalentes

Política fixada para `271.2085.0`: remover somente o componente de raiz
`kotlin-server-271.2085.0`. Membros de payload fora dessa raiz são rejeitados.
O header da própria raiz precisa ser diretório vazio; nenhum arquivo é promovido
por busca de sufixo, maior versão ou descoberta automática de launcher.

Symlinks mantêm alvos relativos e são revalidados no grafo transformado. Hardlinks
TAR, cuja semântica é relativa à raiz do arquivo, exigem o prefixo exato também
no alvo e têm esse prefixo removido explicitamente; continuam cópias verificadas.

Os dez headers repetidos observados são diretórios vazios equivalentes. A exceção
exige TAR, mesmo nome original, permissões, uid/gid, uname/gname e metadados PAX.
Mtime não é aplicado pelo motor e não concede permissões. Mudanças de tipo,
conteúdo, modo, proprietário, PAX ou grafia ambígua bloqueiam. Diretórios com dados,
duplicatas de arquivos regulares (mesmo idênticos), links e duplicatas ZIP seguem
rejeitados. Sem opt-in, headers de diretórios repetidos também seguem bloqueados.

Após normalização, os quatro caminhos contratuais existem literalmente:
`product-info.json`, `bin/intellij-server`, `jbr/bin/java`, `jbr/release`.
Os **221 symlinks internos de jbr/legal** permanecem íntegros, com mapa exato em
`package_contract.links.approved`. Escapes, ciclos, alvos ausentes e escrita sob
links continuam bloqueados, inclusive com mapa explicitamente fornecido.

Build, launcher e runtime permanecem os confirmados na MIG-05C: Kotlin LSP
271.2085.0, produto 2027.1 EAP, intellij-server e JBR 25.0.4.1 /
25.0.4.1+1-b661.7. Java mínimo 25 refere-se ao servidor; não determina JDK dos
projetos. Nenhuma troca de seleção ou atualização do Kotlin produtivo.

## Neovim — verificação documental encerrada; completude do bundle PARCIAL

Foram lidos textos oficiais em refs fixos, sem baixar novas distribuições ou
executar build scripts. As cópias privadas registram URL, Git blob, bytes e SHA-256
em `sources.json`; hashes das licenças raiz Neovim/PlemolJP coincidem com os pins
anteriores. Scripts CMake foram somente tratados como texto.

A [licença raiz v0.12.6](https://github.com/neovim/neovim/blob/v0.12.6/LICENSE.txt)
confirma Apache-2.0, contribuições Vim e condições específicas de arquivos do
runtime e bibliotecas externas. Para eventual distribuição devem ser preservadas
licenças, atribuições e avisos aplicáveis; alterações precisam ser identificadas,
e NOTICE existente não pode ser descartado. Isso não foi convertido em instalador.

As [dependências declaradas](https://github.com/neovim/neovim/blob/v0.12.6/cmake.deps/deps.txt)
e [opções CMake](https://github.com/neovim/neovim/blob/v0.12.6/cmake.deps/CMakeLists.txt)
foram confrontadas com fontes de licença:

| Componente/ref documental | Resultado da leitura |
|---|---|
| [libuv v1.52.1](https://github.com/libuv/libuv/blob/v1.52.1/LICENSE) | MIT, copyright dos contribuidores |
| [LuaJIT fbb36bb6…](https://github.com/LuaJIT/LuaJIT/blob/fbb36bb6bfa88716a47c58bcf9ce9f2ef752abac/COPYRIGHT) | MIT e notas adicionais do arquivo COPYRIGHT |
| [luv 1.52.1-0](https://github.com/luvit/luv/blob/1.52.1-0/LICENSE.txt) | Apache-2.0 |
| [tree-sitter v0.26.13](https://github.com/tree-sitter/tree-sitter/blob/v0.26.13/LICENSE) | MIT |
| [utf8proc v2.11.3](https://github.com/JuliaStrings/utf8proc/blob/v2.11.3/LICENSE.md) | MIT e avisos de dados Unicode |
| [unibilium v2.1.2](https://github.com/neovim/unibilium/blob/v2.1.2/LICENSE) | LGPL-3.0-or-later; LGPLv3 e GPLv3 também arquivadas |
| [xdiff no tag Neovim](https://github.com/neovim/neovim/blob/v0.12.6/src/xdiff/xdiff.h) | Cabeçalho especifica LGPL-2.1-or-later |
| [C v0.24.1](https://github.com/tree-sitter/tree-sitter-c/blob/v0.24.1/LICENSE), [Lua v0.5.0](https://github.com/tree-sitter-grammars/tree-sitter-lua/blob/v0.5.0/LICENSE.md), [Vim v0.8.1](https://github.com/tree-sitter-grammars/tree-sitter-vim/blob/v0.8.1/LICENSE), [Markdown v0.5.3](https://github.com/tree-sitter-grammars/tree-sitter-markdown/blob/v0.5.3/LICENSE) | MIT nas fontes desses parsers |
| [Vimdoc v4.1.0](https://github.com/neovim/tree-sitter-vimdoc/blob/v4.1.0/LICENSE), [Query v0.8.0](https://github.com/tree-sitter-grammars/tree-sitter-query/blob/v0.8.0/LICENSE) | Apache-2.0, não presumir MIT para todos os parsers |

O runtime inspecionado inclui Vim em `doc/uganda.txt`, licença netrw e avisos por
arquivo, conforme inventário MIG-05C reutilizado. `bundle_notices` registra os
dois documentos nomeados, sem inventar LICENSE/NOTICE consolidado ausente.

Bloqueio remanescente: pins e opções do código-fonte não provam quais dependências,
opções e modificações foram ligadas ao binário oficial. Falta fechamento documental
completo dessa correspondência e entrega futura dos textos/avisos aplicáveis,
inclusive componentes mencionados pela raiz que não tiveram pacote de notices
completo obtido neste lote. **Não se afirmou aprovação jurídica ou completude de
redistribuição** com base apenas no ELF, em listas do fonte ou em headers. O
resultado desse fechamento de bundle é PARCIAL, explicitamente preservado no contrato.

## PlemolJP — OFL, copyrights e componentes

A [licença do tag v3.1.0](https://github.com/yuru7/PlemolJP/blob/v3.1.0/LICENSE)
confirma OFL 1.1 para PlemolJP e MIT para scripts. Obrigações documentadas: manter
copyright e licença com as cópias; conservar OFL para o software de fonte; não
vender a fonte isoladamente; respeitar Reserved Font Names em modificações e não
usar autores como endosso. Uma declaração curta com URL não substitui toda essa
documentação. Não houve modificação de TTF ou redistribuição neste lote.

As quatro TTF exigidas foram promovidas a `artifact.required_files`, com os mesmos
caminhos Console NF, nomes PostScript, versão v3.1.0 e hashes individuais da MIG-05C.
O hash do ZIP continua fixando todos os bytes. Name ID 0 foi lido adicionalmente:
inclui atribuições a IBM Plex, Hack/Source Foundry, Nerd Fonts e PlemolJP.

Foram conferidos no mesmo tag:

- [IBM Plex](https://github.com/yuru7/PlemolJP/blob/v3.1.0/source/LICENSE_IBM-Plex):
  OFL 1.1, copyright IBM e RFN Plex.
- [Hack](https://github.com/yuru7/PlemolJP/blob/v3.1.0/source/hack/LICENSE): MIT,
  referência a DejaVu em domínio público e termos Bitstream Vera; estes exigem
  seus avisos e restrições de nomes aplicáveis, além do resumo OFL do derivado.
- [Nerd Fonts](https://github.com/yuru7/PlemolJP/blob/v3.1.0/source/LICENSE_NerdFonts):
  diferencia código MIT, fontes OFL e componentes com licenças próprias.

Verificação dessas fontes documentais: APROVADO. Completude do acompanhamento de
todos os glifos/notices e entrega de licenças junto à futura seleção instalada:
PARCIAL/PENDENTE. O ZIP permanece sem textos de licença separados; os metadados
não incluem todos os textos acima. Preservar copies/atribuições em futuro pacote
de notices, revisar componentes de ícones e não apagar os nomes/copyrights atuais.
Nenhuma fonte binária foi incluída no Git; `bundle_verified` permanece falso.

## Validação e evidências

**29 testes novos + 31 regressões direcionadas = 60 métodos distintos aprovados,
sem skips.** A rechecagem final de cinco contratos/CLI repete métodos desses 31,
não aumenta o total. Rodadas anteriores de 26 e 28 novos não foram contadas duas vezes.

Testes novos usam somente fixtures Python em HOME/XDG/TMPDIR isolados. Cobrem
quatro formatos, políticas malformadas, limites XZ/decompressão, integridade,
prefixos, duplicatas equivalentes e maliciosas, modos/owners/PAX, 221 links
sintéticos, escapes/ciclos/alvos ausentes, hardlinks em cópias, CA fixado por hash,
symlinks em pais, idempotência, rollback/recovery, alterações posteriores e ausência de overwrite.
SIGKILL de worker Python próprio durante 65.536 bytes de CA sintético foi seguido
por retomada em outro processo e verificação, sem tickets em argv, logs ou Git.

Regressões selecionam streaming, três cenários de processos, contratos, resolver,
manifestos, planejamento sem efeitos e CLI bloqueada. Não houve unittest discover
histórico ou testes que iniciem Neovim real. Cenários de instalação/retomada
materializam **somente bytes sintéticos**, nunca payload oficial.

| Arquivo oficial reprocessado | Resultado estático | Arquivos / links / repetições equivalentes |
|---|---|---|
| Kitty 0.49.2 | APROVADO | 652 / 1 / 0 |
| Neovim 0.12.6 | APROVADO | 2.127 / 0 / 0 |
| PlemolJP NF 3.1.0 | APROVADO | 32 / 0 / 0; quatro nomes requeridos |
| Kotlin LSP 271.2085.0 | APROVADO | 861 / 221 / 10 |

Para cada pacote: integridade antes do parsing, igualdade de todos os hashes por
membro com MIG-05C após transformação e integridade da entrada original ao final.
Os arquivos MIG-05C foram apenas lidos; cópias privadas verificadas nesta missão
evitam escrever spool na evidência antiga ou alterar nlink por hardlinks.
`PreparedArchive` foi usado diretamente, sem chamar InstallLab/PersistentLab com
descritores reais. Subprocessos/shell foram bloqueados por mocks durante esse
processamento. Limites externos: address space 1 GiB, CPU 600 s, spool até 4 GiB;
spools próprios foram descartados. Aprovação estática não mede RSS nem comprova ABI.

Evidências privadas ignoradas:
`.local/migration-evidence/mig05d-20261117T161744181182Z/`.
Incluem snapshots, cópias de entrada, manifests normalizados, relatórios estáticos,
probes XZ, copyrights SFNT, 22 fontes documentais catalogadas, logs e resultados
por cenário. `SHA256SUMS` sela evidências; `payload-SHA256SUMS` sela o payload atual.
`integrity.json` distingue alterações autorizadas dos hashes antigos preservados.

## Preservação, pendências e parada

Índices, status, referências, sete stashes e arquivos estáveis dos três worktrees
preexistentes preservados. Origem continua com 17 staged e oito unstaged. Neste
worktree o staging permanece vazio; `.gitignore` conserva só a alteração anterior.
T02, Lualine, lockfiles, shell e configurações produtivas não foram escritos pelo lote.
Observação dinâmica: `tema-atual.json` da origem mudou de hash/tamanho durante a
missão, com modo, índice e status preservados. Nenhum comando do lote escreve
nesse arquivo; autoria da variação é INCONCLUSIVA. A preferência atual foi mantida,
sem restaurar o hash anterior. Ver `dynamic-preference.json` e snapshots privados.
Nenhum checkpoint ou arquivo privado histórico foi reescrito. O ledger de payload
MIG-05C contém naturalmente hashes anteriores dos cinco arquivos agora alterados;
seus deltas foram autorizados, não se tentou restaurar conteúdo antigo.

Mantêm-se bloqueados: instalações/ativações reais dos quatro componentes,
completude de notices/entrega descrita acima, compatibilidade de runtime e
homologação no Mint/ASUS real, `approved_releases` vazio, gerenciador Kotlin futuro,
bootstrap de plugins/toolchains e CLI de mutação geral. Não há certificação de
ACL/xattrs, concorrência externa ou queda física de energia.

Próxima proposta: resolver os notices e sua entrega reproduzível com estes pins,
e planejar preflight real quando houver acesso ao ASUS. Qualquer instalação ou
execução exige autorização específica. PARAR após o checkpoint MIG-05D; nenhuma
fase seguinte ou MIG-DADOS-02 foi iniciada.
