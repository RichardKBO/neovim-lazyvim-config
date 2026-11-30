# MIG-05C — inspeção estática dos bundles oficiais

Missão concluída no escopo autorizado de download, integridade, inspeção estática e
documentação. Conformidade de execução: APROVADO. Nenhum programa dos pacotes foi
executado; nenhuma instalação, ativação, atualização ou publicação foi realizada.

**Aprovação estática de um cenário não autoriza instalação nem comprova execução.**
Os quatro componentes permanecem `resolved=false`, com contratos e motor intactos.
CLI produtiva somente `validate`, `plan` e `preflight`; comandos gerais de mutação
continuam bloqueados. MIG-DADOS-02 não foi iniciada.

## Baseline, autorização e recursos

- Worktree: `~/.config/nvim-migration-bootstrap`, branch `feat/migration-bootstrap`.
- HEAD: `0e33ed172bc1698f03d75da95b00e995708633c3`, sem commits novos.
- Checkpoint MIG-05B acessível; seus 20 registros de evidências e 64 registros do
  payload conferidos novamente no fechamento, sem repetir baterias históricas.
- Área exclusiva, ignorada pelo Git e com raiz `0700`:
  `.local/migration-evidence/mig05c-20261117T155152944704Z/`.
- Pré-verificação: aproximadamente 56,46 GiB livres; orçamento de 6,55 GiB para
  arquivos comprimidos, spool e leituras/evidências, mais reserva sistêmica de
  10 GiB. Não houve extração de payload em diretório de instalação.
- Limites por processo de inspeção: 1 GiB de espaço de endereçamento e 600 s de
  CPU; container TAR até 4 GiB, payload até 2 GiB, membro até 512 MiB, 10.000 nós,
  razão de expansão até 200 e chunks de 64 KiB. Textos selecionados: até 2 MiB
  por arquivo e 64 MiB no inventário; busca complementar limitada a 128 MiB.
- Decodificador XZ privado da inspeção: teto de memória de 256 MiB. Isso não
  altera o teto de 64 MiB do motor MIG-05B. Tabelas ELF são lidas em chunks, com
  teto de 8 MiB para strings; nenhuma ferramenta externa como `ldd` foi usada.

Somente as quatro URLs do manifesto foram solicitadas. Redirects HTTPS foram
restritos aos hosts oficiais de entrega GitHub/JetBrains; URLs assinadas de
redirect não foram gravadas. A tentativa inicial falhou por DNS no sandbox;
uma execução com rede aprovada obteve os quatro arquivos, sem retries ilimitados,
downloads adicionais ou fallback para `latest`. Arquivos de terceiros não foram usados.

## Artefatos e integridade — APROVADO

Autoridade preservada: `bootstrap/manifests/dependencies.json`. Os tamanhos abaixo
foram medidos e os SHA-256 conferidos antes de interpretar qualquer membro.

| Componente | Arquivo oficial | Bytes reais | SHA-256 conferido |
|---|---|---:|---|
| Kitty 0.49.2 | [kitty-0.49.2-x86_64.txz](https://github.com/kovidgoyal/kitty/releases/download/v0.49.2/kitty-0.49.2-x86_64.txz) | 45.897.008 | `d573618b911e9c461bd421b96c13c74c7f1cb2f1ac9c327818d4ff84366cf5c6` |
| Neovim 0.12.6 | [nvim-linux-x86_64.tar.gz](https://github.com/neovim/neovim/releases/download/v0.12.6/nvim-linux-x86_64.tar.gz) | 11.404.582 | `474430d53e6264f6d6dd18db42d6dc9df3a1b56ca9e88a325bbf860e1a811d87` |
| PlemolJP NF 3.1.0 | [PlemolJP_NF_v3.1.0.zip](https://github.com/yuru7/PlemolJP/releases/download/v3.1.0/PlemolJP_NF_v3.1.0.zip) | 153.474.006 | `015142b7ce4fb497ea6eb14567c435b69450eb5028fb7d29c032d1ffb3854abb` |
| Kotlin LSP 271.2085.0 | [kotlin-server-271.2085.0.tar.gz](https://download.jetbrains.com/language-server/kotlin-server/271.2085.0/kotlin-server-271.2085.0.tar.gz) | 373.436.172 | `e398e799027f41749ea33faa57470307d13d40f910961858c7e30adbd778ae08` |

Total: 584.211.768 bytes comprimidos, aproximadamente 557,15 MiB. Os arquivos ficam
somente na área privada ignorada. Não são assets de publicação ou fontes no Git.

## Inventários, permissões e links

Cada inventário registra nome, tipo, modo original, tamanho e SHA-256 dos arquivos
regulares. Nenhum membro foi extraído com `extractall`; links não foram seguidos
nem materializados. Spool é arquivo regular privado, nunca uma instalação.

| Pacote | Cabeçalhos/membros | Arquivos regulares | Links | Payload regular em bytes |
|---|---:|---:|---:|---:|
| Kitty | 702 | 652 | 1 symlink | 165.811.025 |
| Neovim | 2.228 | 2.127 | 0 | 36.040.402 |
| PlemolJP NF | 35 | 32 | 0 | 262.478.260 |
| Kotlin LSP | 1.228; 1.218 nomes únicos | 861 | 221 symlinks | 1.208.856.630 |

APROVADO: ausência de traversal, caminhos absolutos, arquivos especiais, sparse,
bits privilegiados, escapes, alvos ausentes e ciclos nos inventários examinados.
Nenhum hardlink foi encontrado; a política de cópias verificadas foi exercitada
somente com fixtures Python. Modos regulares/diretórios observados: 0644/0755;
o symlink Kitty tem modo de cabeçalho 0777. Tipo e permissão são campos distintos.

Kitty possui apenas `lib/libslang-compiler.so` → `libslang-compiler.so.0.0.0.0`,
com alvo regular no mesmo diretório. Kotlin possui todos os 221 links sob
`kotlin-server-271.2085.0/jbr/legal/`: 55 para cada um de
`../java.base/ASSEMBLY_EXCEPTION`, `ADDITIONAL_LICENSE_INFO`, `LICENSE` e
`README.JAVASE`, mais um para `../java.base/cldr.md`. Os destinos foram resolvidos
no grafo inteiro. Os mapas exatos estão nas evidências; não foram promovidos aos
contratos produtivos. Neovim e fontes exigem mapa vazio para estes arquivos exatos.

Kotlin repete dez cabeçalhos de diretório, inclusive raiz, `lib`, `plugins`,
subdiretórios JNA/pty4j e `license`. São observados sem extração. Não há duplicata
de arquivo regular ou link. O inspetor os registra; o motor permanece estrito.

## Kitty — inspeção PARCIAL; motor FALHOU

Layout `bin/`, `lib/`, `share/`; `bin/kitty` e `bin/kitten` regulares executáveis
ELF64 x86_64. Há 113 arquivos ELF, Python 3.14 empacotado, extensões e bibliotecas
como OpenSSL, FreeType, HarfBuzz, Wayland, xkbcommon e Slang. `bin/kitty` declara
`libpython3.14.so.1.0`, `libc.so.6` e RPATH `$ORIGIN/../lib`. Requisitos ELF e
strings de versões GLIBC por biblioteca estão no relatório, sem executar o loader.

Bloqueios concretos do motor atual:

1. O XZ falha com `LZMAError: Memory usage limit exceeded` no teto de 64 MiB.
   A inspeção separada concluiu com teto de 256 MiB; o mínimo exato não foi medido.
2. `lib/cacert.pem` conflita com `sensitive_path_denied`. A proteção não foi
   enfraquecida; requer decisão futura específica sobre o membro oficial.

Licença fonte GPLv3 conhecida no tag, conforme MIG-05B. Não foi localizado arquivo
consolidado LICENSE/NOTICE por nome no bundle. Busca estática em 180 textos,
17.872.538 bytes, encontrou marcadores em 86 arquivos, incluindo GPLv3 em scripts
e MIT em CSS/helpers. Isso não comprova a cobertura das licenças das 113 unidades
ELF e do conteúdo Python congelado `python-lib.bypy.frozen`; revisão permanece
PARCIAL. Nenhum script de integração ou documentação foi executado/renderizado.

## Neovim — layout/parser APROVADO; notices PARCIAIS

Raiz `nvim-linux-x86_64/`, executável `bin/nvim`, bibliotecas de parsers em
`lib/nvim/parser/` e runtime em `share/nvim/runtime/`. Sem links. O parser original
MIG-05B confirmou os hashes de todos os 2.127 arquivos e o arquivo obrigatório.
Há oito ELF64 x86_64. `bin/nvim` declara `libm.so.6`, `libgcc_s.so.1`, `libc.so.6`
e o loader GNU `/lib64/ld-linux-x86-64.so.2`.

O runtime inclui a licença Vim em `doc/uganda.txt` e licença do netrw em
`pack/dist/opt/netrw/LICENSE.txt`. A busca complementar examinou 2.100 textos e
scripts (21.089.567 bytes), com marcadores em 297 arquivos. A licença fonte
Apache-2.0/contribuições Vim conhecida no
tag não substitui um mapeamento consolidado das dependências ligadas ao binário.
Nenhum LICENSE/NOTICE consolidado da distribuição foi localizado por nome;
completude de notices de terceiros permanece PARCIAL.

Nenhum Neovim real foi iniciado. Presença de runtime e parser seguro não homologa
LazyVim, plugins, ABI no ASUS, UI, clipboard, temas, T02 ou Lualine.

## PlemolJP — quatro fontes APROVADAS estaticamente; notices PARCIAIS

O ZIP contém 32 TTF e três diretórios. Tabelas SFNT `name` foram lidas com limites,
sem ferramentas de fontes, Fontconfig ou renderização. Os quatro arquivos exigidos
ficam em `PlemolJP_NF_v3.1.0/PlemolJPConsole_NF/`:

| Arquivo / nome PostScript exato | SHA-256 do TTF |
|---|---|
| `PlemolJPConsoleNF-Regular.ttf` / `PlemolJPConsoleNF-Regular` | `0dadabb6766f13e31787d26d73467dd613a777e509a8214bc898333299dd4be4` |
| `PlemolJPConsoleNF-Bold.ttf` / `PlemolJPConsoleNF-Bold` | `3bb0a3c19bb1148b2ebbb550a642d95ec10c731bf82a5940e3382c784705664a` |
| `PlemolJPConsoleNF-Italic.ttf` / `PlemolJPConsoleNF-Italic` | `aef3b67ddd252073dc93209ceccdae22166ad750bbfbc6de245cdf479f462b35` |
| `PlemolJPConsoleNF-BoldItalic.ttf` / `PlemolJPConsoleNF-BoldItalic` | `3850f95faa07d1dc62ee808edc86da1da0b6c0e0cfb89e14b343c82191608541` |

Família: `PlemolJP Console NF`; name ID 5 declara `v3.1.0` com dados ttfautohint.
IDs 13/14 declaram SIL OFL 1.1 e sua referência. Não há arquivo de licença/notice
separado no ZIP. Esses metadados não substituem o texto completo e notices de
origem; aquisição adicional não foi autorizada neste lote. Parser MIG-05B aprovou
32 hashes sem links, mas `artifact.required_files` das fontes continua vazio no
manifesto preservado. Uma integração futura deverá fixar o subconjunto exato.
Nenhum TTF foi incluído em arquivo público do repositório ou instalado.

## Kotlin LSP — build/JBR APROVADOS estaticamente; motor FALHOU

Raiz real: `kotlin-server-271.2085.0/`. O contrato atual exige caminhos sem essa
raiz; todos os quatro existem com prefixo, não nos caminhos literais do contrato.
O parser MIG-05B primeiro falha com `stream_duplicate_member`, devido aos dez
cabeçalhos repetidos. Prefixo e duplicatas são bloqueios separados, sem correção
automática nem adaptação do motor neste lote.

`product-info.json` confirma build `271.2085.0`, produto `2027.1 EAP`, Linux/amd64,
launcher `bin/intellij-server`, Java `jbr/bin/java` e `minRequiredJavaVersion: 25`.
Os 250 JARs de `bootClassPathJarNames` e `bin/intellij-server.vmoptions` existem.
Os dois executáveis são ELF64 x86_64. `build.txt` informa `ILS-271.2085.0`.
`kotlin-lsp.sh` é um wrapper depreciado que encaminha ao launcher nativo; foi
somente lido. VM options incluem `-Xms128m`, `-Xmx2048m` e code cache de 512 MiB;
isso não mede consumo total nem certifica recursos do notebook.

`jbr/release` confirma:

- `JAVA_VERSION="25.0.4.1"`;
- `JAVA_RUNTIME_VERSION="25.0.4.1+1-b661.7"`;
- `IMPLEMENTOR="JetBrains s.r.o."`, `JBR-25.0.4.1+1-661.7-nomod`;
- `OS_NAME="Linux"`, `OS_ARCH="x86_64"`, `LIBC="gnu"`.

Os SHA-256 de `product-info.json` e `jbr/release` coincidem byte a byte com as
observações locais registradas na MIG-05B. Isso compara esses dois arquivos,
não a instalação local inteira. Nenhum Java, launcher ou servidor foi iniciado.
Java mínimo 25 é requisito do servidor desta distribuição, não uma conclusão
sobre o JDK de compilação/importação de todos os projetos.

Foram catalogados 67 ELF. Uma tabela de strings do RocksDB ultrapassou o limite
inicial do leitor privado; a leitura complementar em chunks, vinculada ao hash do
membro, confirmou ELF64 x86_64 e suas dependências sem alterar o motor.

Notices: 58 arquivos textuais selecionados, dos quais 47 sob `jbr/legal/`.
Incluem GPLv2, informação adicional sobre Classpath Exception, Assembly Exception
e notices específicos de módulos. `license/third-party-libraries.json` lista
168 entradas; o catálogo filewatcher JNI lista 99. HTMLs do launcher e bibliotecas,
YourKit, JavaHelp, Saxon e Javolution também estão presentes. Catálogos incluem
licenças variadas, não apenas Apache-2.0. Não foram seguidas as URLs referenciadas.
Presença/leitura dos notices não certifica completude jurídica de toda dependência
ou compatibilidade operacional; ambas continuam fora da aprovação produtiva.

## Testes, limites e classificação

APROVADO: **20 testes novos** (11 fixtures do inspetor e nove verificações de bundles)
e **13 regressões direcionadas**, total 33, sem skips. Python de sistema com `-I -B`,
HOME/XDG/TMPDIR privados. Não houve `unittest discover` histórico nem execução de
Neovim, Kitty, Kotlin, JBR, LSP, DAP ou projetos reais.

Cobertura: quatro integridades; inventários e limites; mapas exatos de links;
fontes SFNT; build/JBR e comparação local; classpath; licenças catalogadas; rejeição
de traversal, especiais, links anômalos, corrupção, duplicatas e prefixo inferido;
limites gzip/XZ e truncamento. Regressões usam apenas fixtures Python de MIG-05B.
Não houve alteração de contrato a exigir baterias históricas adicionais.

| Cenário | Resultado | Evidência privada |
|---|---|---|
| Tamanho/SHA dos quatro downloads | APROVADO | `downloads.json`, testes bundles |
| Grafos dos quatro pacotes | APROVADO | `reports/<id>.json`, testes bundles |
| Parser original: Neovim/fontes | APROVADO | `reports/<id>-engine.json` |
| Parser original: Kitty | FALHOU | XZ 64 MiB; caminho PEM também incompatível |
| Parser original: Kotlin | FALHOU | duplicatas; prefixo contratual incompatível |
| Quatro fontes e build/JBR Kotlin | APROVADO estático | inventários, suplemento e testes |
| Completude de notices/integração real | PARCIAL/PENDENTE por pacote | seções anteriores |
| Mint/ASUS, execução, visual e instalação | PENDENTE | sem acesso/aprovação produtiva |

Falhas iniciais dos auxiliares privados, seus ajustes e rechecagens estão em
`audit-events.json`; não foram ocultadas como aprovação do motor. Há logs das
três suites e relatórios por pacote. Nenhum limite produtivo foi aumentado.
Strings GLIBC observadas (até 2.35 no conjunto Kitty, 2.34 no Neovim e 2.28 no
Kotlin) são indícios estáticos; não equivalem a homologação ABI ou definição
automática da versão mínima de Linux Mint. A release real continua desconhecida,
e `approved_releases` permanece vazio.

## Preservação, evidências e próxima etapa

`before.json`/`after.json` e `integrity.json` conferem referências, sete stashes,
índices, conteúdos e modos dos três worktrees preexistentes. Origem permanece em
`feat/guias-linguagens`, HEAD `27106fb77afc58bdaaf496d93e0bbc6e5d37e9b2`, com
17 staged e oito unstaged. Os dois outros worktrees preexistentes permanecem
limpos. Preferências dinâmicas são preservadas, sem restauração de hashes antigos.

Somente este documento e `checkpoint-mig05c.md` foram acrescentados ao payload
público. Arquivos existentes, manifestos, CLI, motor, AGENTS, temas, Lualine, T02,
shell e configuração produtiva não foram modificados. O staging do worktree segue
vazio, `.gitignore` mantém sua alteração anterior e o payload segue não rastreado.

Evidências privadas incluem downloads, auxiliares de inspeção, textos com nomes
opacos, inventários/hash por membro, mapas de links, compatibilidade, testes,
eventos e preservação. `SHA256SUMS` sela essas evidências, inclusive downloads;
`payload-SHA256SUMS` sela os arquivos anteriores do payload e os dois documentos
novos. Spools próprios remanescentes foram removidos e registrados em
`cleanup.json`; downloads íntegros permanecem privados. Não há GC produtivo novo.

Próxima etapa recomendada, somente após autorização: revisar os contratos usando
estes resultados; decidir tratamento exato para XZ/PEM do Kitty, raiz e duplicatas
do Kotlin, subconjunto das fontes e obtenção dos notices faltantes. Qualquer
adaptação do motor exige fixtures específicas e limites explícitos. Reaproveitar
estes downloads apenas após conferir novamente SHA/tamanho. Preflight real do
Mint/ASUS e execução/instalação continuam etapas independentes. PARAR; não iniciar
MIG-05D nem MIG-DADOS-02 automaticamente.
