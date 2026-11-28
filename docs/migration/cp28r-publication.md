# CP28-R / CP28-P — baseline MIG-05E e preparação para publicação

APROVADO para integridade histórica e validação declarativa em laboratório.
Preparação local para distribuição; nenhum push, PR, merge ou instalação produtiva.
Esta consolidação não inicia MIG-05F. AGENTS.md permanece a autoridade canônica.

## Histórico e os dois commits

A MIG-05E recuperada partiu de `feat/migration-bootstrap` em
`0e33ed172bc1698f03d75da95b00e995708633c3`. A CP28-R aprovou os 27 registros de
evidência e os 75 arquivos do payload, os quatro worktrees, índices, sete stashes
e preferências. Essas verificações foram reutilizadas na CP28-P, com nova
conferência dos ledgers como precondição do staging e dos commits autorizados.

1. `chore(bootstrap): preservar baseline declarativa MIG-05E`:
   `87f31b19797a88466fb66683d6fd671d9c8216de`, árvore
   `b3727ead8e01f8f8e63a8f30c4e45a0455bd0aa3`. Registra exatamente os 75 arquivos
   históricos, 868.326 bytes. Cada blob staged e commitado foi comparado por
   SHA-256 aos bytes do payload histórico, incluindo os modos executáveis.
   Nenhuma correção desta preparação foi antecipada nesse commit.
2. `fix(bootstrap): adaptar fixture de clone à baseline versionada`: commit filho
   do anterior, contendo exclusivamente `tests/bootstrap/test_plan.py`, esta nota
   e a advertência em `docs/migration/validation.md`. O SHA completo do segundo
   commit fica no relatório de encerramento, evitando autorreferência nesta nota.

Os ledgers e snapshots históricos permanecem privados e inalterados. Depois do
segundo commit, a comparação do payload histórico deve usar o primeiro commit.
No conteúdo atual, somente o teste de planejamento e `validation.md` diferem
entre os 75 caminhos históricos; esta nota é um arquivo adicional. Essas são
diferenças autorizadas, não motivo para regenerar os ledgers da MIG-05E.
Os HEADs/status nos snapshots antigos registram o passado, não o estado Git após
os dois commits.

## Correção do clone e arquivos efetivamente validados

O problema foi reproduzido no clone local independente do primeiro commit:
`test_local_clone_with_uncommitted_payload_overlay` terminou com
`FileExistsError`, pois `bootstrap/` já existia após o checkout. Não houve execução
de Neovim, SDKs ou gerenciadores.

O teste agora identifica o payload versionado por `git ls-tree HEAD`. Confere os
blobs e modos executáveis contra a origem e os arquivos realmente presentes no
clone. Payload ausente, adicional, alterado, ligado por symlink ou com modo
divergente causa falha; mudanças locais da origem também não são ocultadas.
O caminho versionado não copia nem sobrescreve `bootstrap/`.

O overlay histórico continua distinguido: só é permitido quando não há payload
bootstrap no commit e o destino clonado está ausente. Ele também é conferido
após a cópia; diretório preexistente não permite fallback silencioso. Essa variante
é exercitada com uma fixture sintética, sem importar evidências privadas.

O clone usa transporte local, sem hardlinks, com uma branch e sem tags. Não copia
`.local`, caches ou payload não rastreado no caminho versionado. Hooks são
desativados por comando, sem alterar configuração Git global.

## Evidências históricas e testes desta missão

- MIG-05E histórica: 30 testes novos + 31 regressões direcionadas = 61 métodos
  distintos aprovados, sem skips. Não foram repetidos como bateria nesta missão.
- CP28-R: 30 métodos de ownership aprovados, sem falhas, erros ou skips. Evidência
  reutilizada porque os manifestos, ownership e planejador não foram alterados.
- CP28-P: uma reprodução negativa anterior à correção, com o erro esperado.
  Após a correção, quatro métodos direcionados aprovados, sem falhas, erros ou
  skips, em HOME/XDG/TMPDIR descartáveis, usando `/usr/bin/python3 -I -B`.
  O executor também bloqueou rede e programas fora da seleção Git/Python/Bash.
- A seleção é repetida no clone independente da revisão final; o resultado e os
  SHAs finais pertencem ao relatório de encerramento. Repetições não aumentam
  a contagem de métodos distintos.

Seleção exata em `test_plan.PlanTests`:

```text
test_local_clone_preserves_versioned_or_unversioned_bootstrap
test_versioned_clone_is_checked_without_copy
test_clone_rejects_missing_changed_extra_linked_or_dirty_payload
test_unversioned_overlay_requires_absent_clone_bootstrap
```

O primeiro método executa `validate` e duas vezes `plan --dry-run` sobre o clone:
`validate` retorna 0; `plan` retorna 3 por pendências declaradas, com saída
determinística, `effects=[]` e `executable=false`. Snapshots verificam ausência
de alterações no HOME/XDG e no conteúdo clonado. Isso não testa instalação,
ativação, funcionamento de linguagens ou homologação da máquina nova.
Preflight real não foi executado nesta missão.

## Seleção segura de testes

**Não executar `unittest discover`.** O comando de descoberta em `validation.md`
é histórico e não está autorizado: suites de assets/fidelidade podem iniciar
Neovim real. Ler os métodos antes de selecionar; não transformar uma seleção
Python em autorização para programas instalados.

Em um checkout revisado, a seleção acima pode ser executada assim, mantendo a
raiz do repositório apenas para leitura e isolando HOME/XDG/TMPDIR:

```sh
/usr/bin/python3 -I -B - <<'PY'
import os
from pathlib import Path
import sys
import tempfile
import unittest

repo = Path.cwd()
names = [
    'test_local_clone_preserves_versioned_or_unversioned_bootstrap',
    'test_versioned_clone_is_checked_without_copy',
    'test_clone_rejects_missing_changed_extra_linked_or_dirty_payload',
    'test_unversioned_overlay_requires_absent_clone_bootstrap',
]
with tempfile.TemporaryDirectory(prefix='cp28p-tests-', dir='/tmp') as temporary:
    root = Path(temporary)
    paths = dict(HOME='home', XDG_CONFIG_HOME='config', XDG_DATA_HOME='data',
                 XDG_STATE_HOME='state', XDG_CACHE_HOME='cache', TMPDIR='tmp')
    for name in paths.values():
        (root / name).mkdir(mode=0o700)
    os.environ.clear()
    os.environ.update({key: str(root / value) for key, value in paths.items()})
    os.environ.update(PATH='/usr/bin:/bin', LC_ALL='C.UTF-8',
                      PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0',
                      GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
    os.chdir(root)
    sys.path.insert(0, str(repo / 'tests/bootstrap'))
    from test_plan import PlanTests
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.TestSuite(PlanTests(name) for name in names))
    code = 0 if result.wasSuccessful() else 1
raise SystemExit(code)
PY
```

## Plataforma, gerenciadores e limites operacionais

O destino foi observado como ASUS com Mint 22.2/Noble, x86_64 e Neovim 0.12.6.
Essas observações não homologam a plataforma. `approved_releases` permanece vazio;
fixtures antigas de Mint 22.3 não aprovam o destino. Nenhum manifesto, versão,
pin, perfil, owner ou adaptador foi alterado nesta preparação.

Mantêm-se 88 dependências, 62 plugins, 150 registros, 149 unidades únicas,
14 contratos de gerenciadores, 11 componentes derivados e 13 grupos de conflitos.
APT, bootstrap/manual, Lazy, Mise, npm, gem, SDKMAN, Rustup, Swiftly, pipx,
.NET tools, Mason, Cargo e uv conservam os papéis da MIG-05E. Cargo não ganha
instalação independente; uv continua sem inventário resolvido. Node/Ruby são
Mise; Python Mise permanece opcional/inativo. O bootstrap usa Python de sistema.
Provider não determina por inferência a versão de seus componentes; o lock de
plugins não fixa executáveis Mason. Presença e ordem no PATH não provam seleção
nem funcionamento do consumidor.

A preservação complementar privada mantém artefatos e metadados selecionados,
sem copiar indiscriminadamente SDKs, caches ou venvs. Integridade da cópia,
autenticidade upstream e possibilidade de reprodução são resultados diferentes.
Os dois recibos SHA-512 locais de pacotes Roslyn divergiram dos hashes calculados;
pacotes e recibos originais foram conservados sem correção, com autenticidade
inconclusiva. O backup não autoriza instalação, execução ou redistribuição.

A CLI continua limitada a `validate`, `plan` e `preflight`. `apply`, `verify`,
`resume` e `recover` gerais continuam bloqueados. Os quatro bundles reais e os
demais componentes mantêm pendências de notices, plataforma, runtime e inputs.
Nenhuma instalação produtiva está homologada.

## Proveniência T02 e integração entre branches

O catálogo registra a proveniência aprovada de `lua/config/transparency.lua`
e `docs/transparencia.md`, que não estão integrados nessa localização nesta
baseline. Os assets `bootstrap/assets/neovim/transparency.lua` e a fixture
`tests/bootstrap/fixtures/transparency-approved.lua` estão presentes e selados.
Isso não ativa T02 nem importa automaticamente o estado produtivo de UI.
ASUS continua com T02 desligada, blur zero e tema dinâmico preservado; perfil
ausente/legado conserva a política prevista. A fidelidade visual exige missão própria.

`feat/guias-linguagens` permanece separada, com HEAD histórico
`27106fb77afc58bdaaf496d93e0bbc6e5d37e9b2`, suas alterações staged/unstaged e
preferências preservadas. Não contém em seu HEAD a integração C# PR #43 que
fundamenta o bootstrap. O pin Roslyn do HEAD/índice dessa branch diverge da cópia
de trabalho; não substituir o lock da baseline por ele. Temas Milli/Solarized Osaka
versus Kanagawa/Miasma, seletor/Lualine/T02 e os complementos do AGENTS exigem
reconciliação própria. Preservar o fork Roslyn e seu pin
`d75930cc63bd5e3fb0cc9961965351e554e772f5`, e Kotlin LSP `271.2085.0`.

Os hooks produtivos da baseline também são inputs dos laboratórios: uma futura
integração de fidelidade precisa manter fixtures compatíveis. Não alterar a
`main` local, refs remotas ou os outros worktrees para resolver essas diferenças.

O CP27 integral permanece INCONCLUSIVO no escopo relacionado já examinado pela
CP28-R. CP24/CP25/CP26 estão preservados; não presumir conteúdo do CP27 nem
ampliar a busca para históricos de agentes ou dados pessoais.

Próximas ações dependem de missão própria: revisar o estado remoto antes de
push/PR, transferir e verificar os backups privados, restaurar em layout isolado,
resolver providers/artefatos/notices e homologar o notebook. PARAR após CP28-P.
