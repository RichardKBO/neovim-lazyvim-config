# MIG-05A — motor de artefatos e instalações sintéticas

Motor APROVADO em laboratório. Conformidade de execução PARCIAL pelo desvio
de regressão registrado abaixo. Nenhuma instalação produtiva, atualização, commit ou publicação.
Baseline 0e33ed172bc1698f03d75da95b00e995708633c3; branch feat/migration-bootstrap.

## Implementação

- artifacts.py valida descritores, versão explícita, origem aprovada, proprietário,
  método, plataforma, arquitetura, tamanho, SHA-256 e pendências. Ferramenta
  desabilitada, versão flutuante/inexistente, licença ou digest pendente bloqueiam.
- archives.py verifica integridade antes de interpretar tar, tar.gz, tar.xz e zip.
  Não usa extractall, subprocessos ou ferramentas de arquivo externas. Rejeita
  caminhos absolutos/traversal, separadores Windows, nomes sensíveis, links de
  qualquer espécie, arquivos especiais, sparse, bits privilegiados, colisões e
  duplicatas. Limita tamanho, arquivos, profundidade e razão de descompressão.
- installations.py cria exclusivamente seu próprio HOME/XDG temporário. Não há
  parâmetro de destino produtivo. InstallLab aceita apenas descritores sintéticos
  local-source://laboratory, preflight de fixture aprovado e authorized=True.
- install_fixtures.py gera arquivos pequenos em memória; install_lab.py exercita
  instalação, verificação, segunda execução, seleção, rollback e recovery. Nenhum
  conteúdo de pacote é executado, nem mesmo os arquivos sintéticos com modo 0755.

A fonte autoritativa de versões, dependências e hashes de download continua sendo
bootstrap/manifests/dependencies.json. Não foi criado manifesto concorrente de versões.
Os quatro descritores são campos artifact dessa fonte. manifest.py os valida e
planner.py apresenta artifact_plan sem efeitos, separado de file_plan. Não há
operação de pacote embutida nas transações tipadas de configurações pessoais.
StateStore e SafeRoot são reutilizados; seleção e rollback usam FileTransaction e
seu BackupStore. As bibliotecas anteriores não foram alteradas. O preflight
produtivo permanece sem releases aprovadas; somente a fixture simula Mint 22.3.

## Procedência e componentes reais

Consultas oficiais somente de metadados; nenhum tar, zip, fonte ou binário das
releases consultadas foi baixado ou instalado. O motor não executa conteúdo dos
pacotes. Uma regressão anterior de T02 executou o Neovim já instalado, conforme
o desvio de escopo registrado abaixo. Os digests abaixo vêm da API de assets de release
GitHub; a comparação dos bytes ocorrerá antes de qualquer futura extração autorizada.

| Componente | Metadados confirmados | Pendências que bloqueiam instalação |
|---|---|---|
| [Kitty 0.49.2](https://github.com/kovidgoyal/kitty/releases/tag/v0.49.2) | x86_64.txz, 45.897.008 bytes, SHA-256 no manifesto | layout, links, licenças, bibliotecas e motor para arquivo maior |
| [Neovim 0.12.6](https://github.com/neovim/neovim/releases/tag/v0.12.6) | linux-x86_64.tar.gz, 11.404.582 bytes, SHA-256 no manifesto | conteúdo, links, licenças e compatibilidade libc/runtime |
| [PlemolJP NF 3.1.0](https://github.com/yuru7/PlemolJP/releases/tag/v3.1.0) | pacote candidato NF, 153.474.006 bytes, SHA-256 no manifesto | subconjunto Console NF, quatro nomes PostScript e notices do arquivo |
| [Kotlin LSP 271.2085.0](https://github.com/Kotlin/kotlin-lsp) | versão preservada da baseline; origem oficial | URL, digest, tamanho, launcher e JDK/JBR dessa versão ainda não comprovados |

A versão candidata PlemolJP 3.1.0 corresponde à observação já registrada e foi
consultada por tag fixa, sem escolher latest. O pacote NF não comprova sozinho os
arquivos Console NF. A [licença oficial](https://github.com/yuru7/PlemolJP/blob/main/LICENSE)
indica SIL OFL 1.1 para fontes; as licenças/notices do pacote e os nomes precisam
ser conferidos. Nenhum arquivo de fonte foi redistribuído. assets.json aponta para
a autoridade dependencies.json; seu sha256 nulo é do asset binário NÃO incluído,
não uma afirmação de que o checksum de download continua desconhecido.

O tag Kotlin consultado não foi encontrado; isso não prova ausência da versão em
outra distribuição oficial. O [README atual](https://github.com/Kotlin/kotlin-lsp/blob/main/README.md)
confirma bin/intellij-server para a CLI atual, não homologa o pacote fixado.
Servidor, launcher e JDK/JBR são campos distintos; a dependência antiga no SDK Kotlin
permanece explicitamente sob revisão, sem inferir requisito do servidor a partir do
compilador. Status/check/install/verify/rollback e consulta explícita de novidades
são contratos futuros do adaptador Kotlin. Nenhuma troca ou atualização do servidor.
RichardKBO/roslyn.nvim e d75930cc63bd5e3fb0cc9961965351e554e772f5 foram preservados.

Os três primeiros possuem metadados de download resolvidos. TODOS os quatro
continuam resolved=false, com motivos explícitos; nenhum é instalável nesta fase.

## Estado, idempotência e recuperação

O laboratório usa versions/<id>/<versão>/linux-x86_64, cache por SHA e staging
exclusivo. Antes de publicar, confere arquivos exigidos, hashes, tamanhos, modos e
inventário integral. Receipt e journal vinculam o descritor, conteúdo e ownership.
Uma versão preexistente sem registro próprio, owner conflitante ou conteúdo alterado
bloqueia. O cache também é verificado e nunca sobrescrito para corrigir corrupção.

Publicação de diretório usa renameat2(RENAME_NOREPLACE) via ctypes da biblioteca
padrão, com fds confinados e fsync. Destino existente, mesmo vazio ou criado no ponto
de publicação, permanece intacto. Ausência desse recurso falha de modo seguro;
não há fallback de rename que sobrescreva diretórios.

Os checkpoints distinguem preparing/prepared/published/recovered. Interrupção após
publicação é reconhecida pelo receipt e inventário, sem reescrever payload.
Preparação parcial íntegra pode ser movida para quarentena e refeita; staging
alterado posteriormente bloqueia. Seleção é um JSON privado, não PATH, launcher,
symlink ou aplicativo. Ativação exige autorização; falha anterior à ativação mantém
a seleção anterior. Rollback usa o backup transacional e valida a versão anterior.
Recovery coloca somente uma versão própria em quarentena e não apaga pacotes.
Edições posteriores em payload/seleção são preservadas como conflito.

## Testes e limites

27 testes novos APROVADOS (24 de artefatos/instalação e três de cache/contratos),
30 regressões direcionadas APROVADAS e um smoke do entrypoint sintético APROVADO.
Uma rechecagem pontual confirmou a guarda de ferramentas disabled. Sem skips.

Desvio de escopo: a seleção de regressões incluiu indevidamente
test_real_neovim_profiles_missing_profile_and_style_independence, que iniciou o
Neovim existente seis vezes com --headless -u NONE -i NONE em HOME/XDG
descartáveis. Isso contrariou a restrição MIG-05A de não executar componentes
reais. Os testes passaram, mas essa conformidade é PARCIAL. Não houve instalação
nem atualização; os plugins produtivos não foram carregados. Preservar o log
original, registrar a ocorrência e não repetir esse teste nesta linha de trabalho
sem autorização explícita. O motor de instalação em si utilizou apenas fixtures.

Cobertura: quatro formatos, integridade, truncamento, versão, arquitetura, origem,
traversal, symlink/hardlink/FIFO, limites, publicação sem overwrite, cache,
interrupções, idempotência, seleção, rollback, recovery, ownership, conflitos,
caminhos com espaços, HOME/XDG isolados e CLI somente de leitura.

```sh
/usr/bin/python3 -I -B bootstrap/install_lab.py
```

CLI produtiva permanece validate/plan/preflight. apply/resume/recover/verify gerais
continuam bloqueados. O plano global mantém executable=false e effects=[].

Limites reais: não existe downloader, adaptador APT, instalador real nem ativação
produtiva. Limites padrão do parser são 2 MiB de arquivo, 8 MiB de container tar,
4 MiB total, 1 MiB por membro, 128 entradas e razão 200; limites configuráveis têm
tetos conservadores, incluindo 32 MiB para blobs. Kitty/fontes reais exigem fluxo
streaming dedicado, ainda PENDENTE. Links legítimos de pacotes reais também exigem
política revisada; hoje todos são rejeitados. Não homologa execução ELF, ABI/libc,
JDK, UI, drivers, compositor, ACL/xattrs ou queda física de energia.

Retomada foi testada por falhas simuladas com fixture viva e journal preservado.
Reabertura operacional entre processos, SIGKILL real e aplicação a HOME existente
não foram habilitadas. Um escritor cooperativo; nenhum suporte produtivo declarado.
Não executar automaticamente código de manifestos ou pacotes ao estender o motor.

Evidências privadas: .local/migration-evidence/mig05a-20261117T002150818629Z/.
Ver checkpoint-mig05a.md para retomada. MIG-DADOS-02 não foi iniciada.
