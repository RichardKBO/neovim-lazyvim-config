# MIG-05B — streaming, links e retomada entre processos

APROVADO no escopo de laboratório sintético e preparação de contratos.
Nenhuma instalação produtiva, execução de componentes reais, commit ou publicação.
Worktree feat/migration-bootstrap, baseline 0e33ed172bc1698f03d75da95b00e995708633c3.
O checkpoint MIG-05A e seus ledgers foram conferidos sem repetir inventários.

## Componentes implementados

- streams.py: leitura por fds confinados, SHA-256/tamanho completos antes de parsing,
  checks de owner/tipo/nlink, chunks limitados e detecção de alterações da origem.
  Cache novo é publicado por renameat2 NOREPLACE, sem substituir arquivo existente.
- stream_archives.py: planejamento sem payload em RAM para tar, tar.gz, tar.xz e
  zip. Tar comprimido usa spool privado em disco. Metadados GNU/PAX, diretórios
  implícitos, tamanho, contagem, profundidade e razões de expansão têm limites.
- stream_sessions.py: PersistentLab, criado somente sob /tmp/mig05b-lab-*, com
  HOME/XDG próprios, owner/permissões restritos e marcador de identidade assinado
  por HMAC. Reabertura exige ticket; ele circula apenas em memória/IPC, nunca logs
  ou Git. A assinatura vincula identidade, sessão e limites.
- stream_lab.py: worker de testes com stdin JSON limitado e ações fixas. Reabre
  somente laboratório autenticado; recusa componentes reais e comandos desconhecidos.
  Não é uma extensão da CLI produtiva.

A biblioteca MIG-05A de arquivos pequenos continua disponível e foi regredida.
Os primitives SafeRoot/StateStore/FileTransaction/BackupStore não foram alterados.
Seleção e rollback continuam usando as transações anteriores; payload grande usa
staging privado e publicação atômica sem overwrite, mantendo versões anteriores.
Não existe downloader nem instalador produtivo nesta entrega.

## Integridade e política de links

A verificação do arquivo é feita antes da leitura dos seus membros. O plano contém
hash/tamanho/modo de cada arquivo e os fds permanecem fixados durante a operação.
Nenhum caminho é interpretado por shell. Caminhos absolutos, traversal, arquivos
especiais, bits privilegiados, duplicatas e colisões são rejeitados.

Links exigem allowlist exata de nome, tipo e alvo. O grafo é validado antes de
materializar o payload. Resolução respeita a semântica POSIX de .. depois de
expandir aliases. Alvos fora da raiz, inexistentes, ciclos e escrita sob link são
bloqueados. Aliases de diretório confinados são permitidos sem segui-los no inventário.
Symlinks são criados por último; a verificação/recovery lê seus alvos sem dereferenciar.

Hardlinks de arquivo são normalizados em cópias verificadas, com orçamento cobrado
por cópia. Não preservam inode compartilhado. Pacote que dependa dessa semântica
precisa de revisão específica. Não aplicar esse normalizador a backups de projetos:
a futura MIG-DADOS-02 tem requisitos próprios de preservação de Git/links/permissões.

## Retomada e recuperação

A sessão persiste entre processos Python enquanto seu diretório temporário existir
E o controlador conservar o ticket privado. Não há promessa de persistência após
reboot/limpeza de /tmp nem recuperação sem ticket. Os testes descartam suas sessões.

O journal vincula sessão, spec, política de links, manifesto e operação pendente.
Antes da publicação registra a identidade do diretório staged. Após SIGKILL, somente
o mesmo inode e conteúdo podem ser reconhecidos como versão publicada; uma cópia
externa idêntica é rejeitada. A segunda instalação satisfeita não reescreve payload
nem checkpoint. Escritores concorrentes são bloqueados pelo lock cooperativo.

Durante cópia em staging pode existir um arquivo incompleto, ainda não publicado.
Retomada verifica o prefixo contra o membro do arquivo íntegro. Prefixo esperado é
preservado em quarentena antes de refazer staging; edição posterior ou item estranho
bloqueia. A movimentação para quarentena tem intenção registrada e pode ser reconhecida
após interrupção. Cache completo também é revalidado; corrupção não é corrigida por
sobrescrita automática.

Rollback entre processos confere a versão anterior e restaura apenas a seleção
pertencente à execução. Recovery de versões completas coloca arquivos próprios em
quarentena e mantém edições posteriores como conflito. Recovery direto de staging
parcial pode bloquear: usar retomada validada com o arquivo de origem/cache íntegro.
Não apaga pacotes compartilhados. Restos privados de spool/cache temporário após
interrupção não são adotados como instalação; não há garbage collector automático.

## Fontes oficiais e contratos

Versions/digests continuam exclusivamente em dependencies.json. package_contract
explicita origem da licença, revisão do bundle, política de links e checks pendentes;
não duplica versão ou layout. Contratos pendentes não podem ser marcados resolved.
O plano mostra package_review, permanece executable=false e não executa instalações.

| Componente | Resultado de procedência | Estado |
|---|---|---|
| Kitty 0.49.2 | URL/size/SHA já fixos; [licença no tag](https://github.com/kovidgoyal/kitty/blob/v0.49.2/LICENSE) confirmada como texto GPL v3 | bundle/layout/links/ABI pendentes |
| Neovim 0.12.6 | URL/size/SHA já fixos; [licença no tag](https://github.com/neovim/neovim/blob/v0.12.6/LICENSE.txt) Apache 2.0 e contribuições sob Vim license | notices/layout/links/ABI pendentes |
| PlemolJP NF 3.1.0 | pacote candidato e digest fixos; [licença no tag](https://github.com/yuru7/PlemolJP/blob/v3.1.0/LICENSE) OFL 1.1 para fontes e MIT para scripts | subconjunto Console NF, quatro PostScript names e notices pendentes |
| Kotlin LSP 271.2085.0 | distribuição standalone exata encontrada e checksum oficial obtido | bundle/JBR/licenças de terceiros/links/ABI pendentes |

Nenhum arquivo dos pacotes reais foi baixado ou executado. Foram consultados somente
metadados, textos de licença/checksum e cabeçalhos HTTP. Source licenses não provam
sozinhas licenças/notices de todos os componentes dos bundles. Todos os quatro
permanecem resolved=false. Nenhuma fonte binária foi incluída no repositório.

### Kotlin: distribuição correta e runtime

O tag correto é [kotlin-lsp/v271.2085.0](https://github.com/Kotlin/kotlin-lsp/releases/tag/kotlin-lsp/v271.2085.0),
não 271.2085.0 isolado. O release lista separadamente a extensão VS Code 0.0.86 e o
standalone para outros editores. O contrato usa o standalone Linux x64 tar.gz,
não VSIX nem outro servidor.

URL publicada: https://download.jetbrains.com/language-server/kotlin-server/271.2085.0/kotlin-server-271.2085.0.tar.gz
Tamanho HEAD: 373436172 bytes.
SHA-256 do arquivo oficial .sha256:
`e398e799027f41749ea33faa57470307d13d40f910961858c7e30adbd778ae08`.
O domínio externo é aceito somente para esse projeto e o prefixo da versão exata;
URLs privadas, host/versão diferentes ou traversal codificado são rejeitados.

A observação READ-ONLY de product-info.json da instalação aprovada mostra build
271.2085.0, produto 2027.1, launcher bin/intellij-server e java jbr/bin/java.
jbr/release informa Java 25.0.4.1 / runtime 25.0.4.1+1-b661.7, JetBrains.
Isso é evidência LOCAL do build correspondente, ainda não uma comparação com os
bytes do arquivo upstream. O bundle precisa ser verificado antes de ativação.
Nenhum java --version ou launcher foi executado.

A [licença fonte no tag](https://github.com/Kotlin/kotlin-lsp/blob/kotlin-lsp/v271.2085.0/LICENSE.txt)
é Apache 2.0; os avisos da distribuição/JBR continuam pendentes. O LSP deixou de
ter dependência automática no SDK do compilador Kotlin: runtime empacotado do
servidor e JDK de compilação/importação de projetos são papéis distintos. Não foi
inventada versão mínima de JDK externo nem modificado o runtime produtivo.
Consulta de novidades não autoriza atualização; 271.2085.0 permanece fixada.
RichardKBO/roslyn.nvim e d75930cc63bd5e3fb0cc9961965351e554e772f5 preservados.

## Testes e limites

28 testes novos: 15 streaming/links, 10 sessões/processos e três contratos.
37 regressões direcionadas: resolução/extrator pequenos, cache, transações,
manifestos, pins, planejamento, CLI e preflight. Todos APROVADOS, sem skips.
Nenhum teste Neovim/JVM/Kitty/LSP/DAP/font tool foi executado. O desvio histórico
MIG-05A permanece registrado; sua regressão Neovim não foi repetida.

Fixture grande: 34611200 bytes de tar / 34603008 bytes (33 MiB) de payload.
Pico de novas alocações Python rastreadas: 229306 bytes. Não mede RSS, memória
anterior ao teste, buffers nativos ou page cache. O teste bloqueia leituras via
Path.read_bytes e subprocessos no caminho de instalação em outro cenário.

Quedas reais de processos Python próprios (SIGKILL), sem componentes reais:
durante membro, após cache, após publicação e antes de ativação. Também testados
rollback/recovery em processos independentes, prefixo editado, transplante de
registry, ticket incorreto, marcador adulterado, competição e destino idêntico estranho.

Limites padrão: arquivo 1 GiB, tar descomprimido 4 GiB, payload 2 GiB, membro
512 MiB, 10000 nós, chunks 64 KiB, metadata por leitura 256 KiB/total 16 MiB e
razão 200. Há tetos máximos explícitos. ZIP64/multivolume/criptografia/compressões
não aprovadas continuam bloqueados. Spool usa disco; planejar espaço real antes
de qualquer futura operação produtiva. Testes não homologam queda física de energia,
ACL/xattrs, concorrência com editor externo, execução ELF/JVM ou notebook real.

CLI produtiva permanece validate/plan/preflight. Worker com ticket não habilita
apply/resume/recover/verify gerais. Não registrar tickets em logs, argumentos ou Git.
Evidências privadas: .local/migration-evidence/mig05b-20261117T142723740908Z/.
MIG-DADOS-02 e qualquer fase seguinte não foram iniciadas.
