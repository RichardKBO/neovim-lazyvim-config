# Validacao: MIG-02 e primeiro nucleo MIG-03

> **Advertência CP28-P:** o comando `unittest discover` abaixo é um registro
> histórico do núcleo MIG-03, não uma autorização atual. A descoberta
> indiscriminada não está autorizada: suites posteriores podem iniciar Neovim
> real. Selecionar métodos explicitamente, após inspeção, com
> `/usr/bin/python3 -I -B` e HOME/XDG/TMPDIR descartáveis. Ver a seleção e os
> limites atuais em [cp28r-publication.md](cp28r-publication.md).

Executar exclusivamente em ambiente isolado, com Python de sistema:

```sh
/usr/bin/python3 -B -m unittest discover -s tests/bootstrap -p 'test_*.py' -v
```

Nao executar bootstrap ou checkhealth do Neovim principal nesta fase.
Os testes de CLI usam HOME/XDG descartaveis, PATH sem instaladores e snapshots
de conteudo/metadados. Planejamento tambem e exercitado com APIs de subprocesso,
rede e escrita bloqueadas. Nenhum segredo real e usado; o valor de credencial
dos testes negativos e sintetico e deve ser ocultado pela mensagem de erro.

| Escopo | Evidencia pretendida | Limite |
|---|---|---|
| Manifestos | tipos, duplicatas, ciclos, ownership, versoes e paths | nao verifica artefatos remotos |
| Roslyn/Lazy | origem e commits obrigatorios | nao inicia servidores |
| Selecao | dependencias compartilhadas unicas, hosts Mason e modulos | nao instala ferramentas |
| Dry-run | duas execucoes iguais, sem arquivos/cache/logs | nao comprova idempotencia de apply |
| Operacoes futuras | apply/verify/resume/recover recusados, inclusive com dry-run | nao implementa falha/retomada real |
| Clone local | clone sem rede + overlay do payload ainda nao commitado | nao equivale a clone publicado com instalacao |
| Backup MIG-02 | hashes, membros, fsck, stashes e staging restaurados | nao altera originais |

Cada resultado sera APROVADO, PARCIAL, FALHOU, PENDENTE ou INCONCLUSIVO, com
identificacao de mock, laboratorio, producao ou validacao visual.
Os artefatos de execucao e backups sao externos ao Git; nao publicar paths privados,
credenciais, caches ou logs integrais nos manifests.

## Homologacao futura no ASUS

Com acesso real: detectar release Mint/sessao/compositor; resolver pacotes e hashes;
testar clone publicado + instalacao explicita, segunda execucao sem mudancas,
falha/retomada e recuperacao com configuracao preexistente/editada pelo usuario.
Validar fonte regular/negrito/italico, glifos, escala, clipboard, Fn e atalhos.
Kitty opacity 0.70 deve ser avaliada separadamente dos fundos do Neovim/Lualine,
T02 e temas. Nao pressupor blur XFCE, nao trocar compositor automaticamente.

Para cada linguagem aplicavel: A biblioteca, B consumidor pela dependencia nativa,
LSP, build/run, menu/geradores, A-B-A, cancelamento e negativos; F5/F6/F7/F8 conforme
suporte real. Nao inventar suporte F6 JavaScript ou DAP SQL.

| Linguagem | Cenarios reais |
|---|---|
| C# | AppB/LibraryA ProjectReference, selecao, adicao, duplicata, cancelamento, build/run, Roslyn, F6/F8 e NetCoreDbg |
| C++ | Meson e CMake legado, biblioteca/consumidor, targets/presets, Allman e CodeLLDB |
| Java/Kotlin | Maven/Gradle, geradores/package, multiplas mains, LSP e DAP |
| Rust/Go | dependencias locais nativas, menus, build/test/lint e DAP |
| Python/Ruby | dependencia local, ambiente correto, LSP/lint e DAP |
| TypeScript | dependencia local, ESM, TSX fixado, VTSLS, menus e F6/F8 |
| JavaScript | cobertura efetiva do LSP/Node; ausencia de despacho F6 proprio |
| Swift | SwiftPM path dependency, targets/templates, SourceKit e LLDB-DAP |
| PHP | Composer path repository, CLI/HTTP, BrowserSync e Xdebug |
| SQL | bancos descartaveis SQLite/MySQL, selecao/cancelamento e arquivo nao salvo |
| Auxiliares | JSON/Lua/CMake/Meson e cobertura efetiva Shell/TOML/HTML/CSS |

ProjectReference: selecao visual foi aprovada manualmente apos C21; adicao real,
build AppB/LibraryA, duplicacao e cancelamento foram comprovados. Nao repetir na
origem. Essas evidencias historicas definem expectativas para a maquina nova.
C++ PR #42, T02 e auditorias anteriores permanecem preservados.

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
