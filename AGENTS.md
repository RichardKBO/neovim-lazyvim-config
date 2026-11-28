# Instruções para agentes — Neovim/LazyVim

Este repositório contém uma configuração modular de Neovim/LazyVim, com infraestrutura global e módulos específicos em `lua/languages/<linguagem>/`.

## Antes de qualquer mutação

- Inspecionar `git status --short --branch`, `git diff --cached`, `git diff`, arquivos não rastreados, stashes e preferências locais.
- Não presumir uma working tree limpa. Preservar staging, alterações locais e os sete stashes historicamente observados.
- Proteger `tema-atual.json`, `lazy-lock.json`, temas, Lualine e a transparência T02.
- Não executar `git reset`, `git clean`, `git stash pop`, checkout ou restore destrutivo, force-push ou `git add .` sem aprovação explícita.
- Solicitar aprovação antes de qualquer alteração persistente, operação destrutiva, instalação, atualização ou remoção de dependências, plugins, SDKs ou servidores.

## Arquitetura

- Manter lógica comum em `lua/config/` e `lua/plugins/` somente quando ela for realmente compartilhada.
- Preservar particularidades de cada linguagem em `lua/languages/<linguagem>/`.
- Reutilizar toolchains e dependências existentes; não instalar `latest` durante bootstrap ou regressão.
- Não confundir solução, projeto, cwd, workspace, buffer e seleção de target.
- Não alterar a política central de transparência para contornar problemas de tema ou Lualine sem regressão comprovada.

## Testes e evidências

- Reutilizar logs, laboratórios e testes existentes antes de recriar ambientes ou repetir auditorias concluídas.
- Executar baterias de inspeções e testes independentes em laboratórios isolados, protegendo os originais e evitando gravação no ambiente principal.
- Para validações por linguagem, usar projeto A como biblioteca e projeto B como consumidor por meio da dependência nativa do ecossistema; validar build, execução, LSP, menus, geradores, F5/F6/F7/F8 quando suportados, alternância A→B→A, cancelamento e cenários negativos.
- Classificar cada resultado como `APROVADO`, `PARCIAL`, `FALHOU`, `PENDENTE` ou `INCONCLUSIVO`, sempre indicando a evidência e distinguindo mock, laboratório, produção e validação visual.

## Trabalho entre agentes

- Apenas um agente pode modificar a working tree por vez. Codex e Copilot não devem editar simultaneamente os mesmos arquivos.
- Agrupar leituras e verificações independentes; pausar nas fronteiras de risco ou autorização.
- Em cada transferência, registrar branch, HEAD, staging, unstaged, arquivos tocados, evidências, limitações e próxima ação.
- Não declarar como integrado em produção algo validado apenas em laboratório ou protótipo.

## Estado técnico preservado

- O C++ PR #42 está integrado; não repetir sua auditoria sem uma causa nova.
- A transparência T02 foi aprovada; preservar seu módulo, testes e documentação.
- O Kotlin LSP `271.2085.0` está funcional no escopo validado; não tratar o gerenciador futuro como implementado.
- O C# PR #43 esta integrado: Roslyn, F6/F8, DAP e ProjectReference possuem evidencias validadas.
- A selecao visual de ProjectReference foi aprovada manualmente apos C21; adicao real, build AppB/LibraryA, duplicacao e cancelamento foram comprovados. Nao repetir na origem; homologar na maquina nova.

## Documentação

- Manter o `README.md` curto e usar `docs/` para detalhes técnicos e evidências.
- Preservar o histórico cumulativo e distinguir plano, protótipo, laboratório e funcionalidade integrada.

## Migracao MIG-02 / nucleo MIG-03

- A autorizacao do lote inclui backup seletivo, fetch focalizado, worktree isolado, estes 15 arquivos e testes; nao pedir novas aprovacoes dentro desse escopo.
- Nao instalar, atualizar software, modificar a configuracao ativa, criar commits, push ou PR neste lote.
- bootstrap implementa somente validacao de manifestos e planejamento sem efeitos. apply/verify/resume/recover ainda nao estao implementados.
- Perfis sao dados inativos: ausencia de perfil preservara o desktop; ASUS tem T02 explicitamente desativada e blur desligado. Preservar T02, temas e Lualine.
- Nao inferir hardware, compositor ou release instalado: notebook ainda sem acesso real.
- Executar testes com Python de sistema, -B e HOME/XDG isolados; nenhum teste pode instalar ferramentas ou iniciar o Neovim principal.
- Sem segredos nos manifestos, logs ou Git. Versoes/artifacts incompletos bloqueiam apply; nao resolver para latest.

## MIG-04A — escopo da retomada

- Autorizado implementar estado, backup allowlisted, recovery/retomada e testes somente no worktree isolado. Nenhum commit, push, PR, instalacao ou alteracao produtiva.
- FileTransaction e API interna de arquivos regulares, testada em HOME/XDG descartaveis. Nao anunciar como apply/resume/recover geral do bootstrap.
- CLI validate/plan e contratos MIG-03 permanecem intactos; comandos de mutacao da CLI continuam bloqueados.
- Estado e backups locais nao pertencem ao Git. Preservar preferencias pessoais atuais, mesmo quando diferirem de backups historicos.
- Um escritor cooperativo; nao certificar concorrencia com editores externos, ACL/xattrs ou queda real de energia. Ver docs/migration/mig04a.md.

## MIG-04B — integracao e diagnostico

- Autorizado integrar planos tipados, preflight Linux Mint somente de leitura e testes no worktree; nenhuma instalacao, sudo, commit, push, PR ou alteracao produtiva.
- CLI disponivel: validate, plan e preflight. apply/verify/resume/recover gerais continuam bloqueados; APIs de transacao somente nos laboratorios autorizados.
- Nao interpretar manifesto como comandos. Manter allowlist, asset SHA-256, dependencias, preservacao e precondicoes verificadas antes de escrever.
- Preflight observa o host atual, nao presume ASUS e nao aprova Ubuntu genericamente. approved_releases continua vazio ate evidencia real aprovada.
- Dados privados/evidencias devem ficar ignorados; nao usar git add -f. Ver docs/migration/mig04b.md.

## MIG-04C — assets e laboratório

- Autorizados assets textuais revisados, perfis, atalhos e planos concretos somente neste worktree; nenhuma instalação, ativação produtiva ou publicação.
- CLI permanece validate/plan/preflight. Harness separado cria seu próprio HOME/XDG; não aceitar HOME produtivo como destino.
- ASUS mantém T02 false, legado/missing profile preserva T02; tema dinâmico não deve ser sobrescrito. Hook produtivo permanece intacto.
- Não gerar projetos iniciais automaticamente. Todos os projetos reais pertencem à futura MIG-DADOS-02, separada do bootstrap.
- Fontes binárias e instaladores incompletos permanecem bloqueados. Gerenciador Kotlin apenas planejado. Ver docs/migration/mig04c.md.

## MIG-05A — motor somente de laboratório

- Autorizados motor de artefatos/extração, instalações versionadas sintéticas e testes no worktree. Nenhuma instalação real, transporte de binários ou mudança produtiva.
- Versões/dependências/digests vêm de dependencies.json; metadados de release não equivalem a artefatos instaláveis. Todos os quatro componentes reais continuam bloqueados.
- InstallLab cria seu próprio HOME/XDG; não recebe destino produtivo. CLI geral permanece validate/plan/preflight.
- Limites de tamanho, todos os links rejeitados e retomada entre processos ainda pendente: não declarar os instaladores Kitty/fontes/Kotlin prontos.
- Última missão da sessão: consultar docs/migration/checkpoint-mig05a.md e parar; não iniciar MIG-05B automaticamente.
- Nesta linha MIG-05, usar apenas fixtures Python; não iniciar Neovim/Kitty/Kotlin reais sem autorização explícita. A regressão Neovim indevida consta no checkpoint e não deve ser repetida.

## MIG-05B — streaming e sessões entre processos

- Autorizadas implementações no worktree e testes exclusivamente com fixtures Python. Nenhum componente real deve ser iniciado nesta linha sem autorização explícita.
- PersistentLab só reabre sessões privadas autenticadas no namespace /tmp/mig05b-lab-*. Tickets nunca pertencem a logs, argv ou Git.
- Links precisam de política exata e grafo confinado; hardlinks são cópias verificadas. Esse normalizador não serve para migração integral de projetos.
- Versões/digests/contratos continuam em dependencies.json. Kotlin 271.2085.0 não foi atualizado; fontes de licença não homologam bundles. Quatro componentes reais continuam bloqueados.
- CLI produtiva continua validate/plan/preflight. Ver docs/migration/mig05b.md e checkpoint-mig05b.md; não iniciar fase seguinte automaticamente.
