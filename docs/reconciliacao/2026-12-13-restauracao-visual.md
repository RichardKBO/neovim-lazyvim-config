# Restauração visual do Neovim — 13/12/2026

O clone novo veio de `RichardKBO/neovim-lazyvim-config`, branch `main`, commit `0e33ed172bc1698f03d75da95b00e995708633c3`. A main usa CosmicInk/LEGO. A Lualine Powerline foi restaurada arquivo a arquivo do stash publicado `41c7867bade78474974fa667cea7968ce8dc8257`, com separadores Powerline, modo completo e cores dinâmicas. Sua implementação usa as integrações LazyVim do repositório do RichardKBO. O seletor mantém as variantes Solarized Osaka e grava o tema somente ao confirmar.

A transparência agora abrange editor, janelas flutuantes, Explorer, avisos e superfícies de autocomplete. A configuração retira o fundo desses grupos, preservando as cores do texto e os destaques de seleção. A opacidade e o blur são fornecidos pelo próprio terminal. A validação comparou seis temas, incluindo as duas variantes Osaka, a prévia, o cancelamento, a gravação da preferência e o grupo de fundo de um Explorer aberto.

O aviso de autocomplete vinha da biblioteca Rust ausente do Blink. A release oficial `v1.10.2` corresponde ao commit `78336bc89ee5365633bcf754d93df01678b5c08f` do lockfile. O binário Linux GNU teve SHA-256 conferido antes da instalação. Os outros 60 plugins já estavam nos commits registrados. Os 24 pacotes Mason, 46 parsers e as ferramentas externas instaladas foram reaproveitados.

O `compile_commands.json` do PrimeiroProjetoCPP foi regenerado com GCC na raiz nova do projeto. O `clangd` consulta os drivers GCC de sistema explicitamente autorizados na configuração. A compilação, a execução e o diagnóstico de `src/main.cpp` passaram; o verificador `clangd --check` retornou zero erros. Os hashes de `meson.build` e `src/main.cpp` coincidem com os anteriores.

Os geradores globais, os atalhos de linguagem e os módulos funcionais previamente validados foram reaplicados seletivamente sobre o clone. A configuração anterior, o cache Lua anterior, o build anterior de C++ e os logs estão em `~/.local/state/nvim-clean-2026-12-13.DubrOGOc`. O diretório de projetos continua em `~/nvim/Projetos`.

## Inicialização do JDTLS

O log do Eclipse no cache do PrimeiroProjetoJava registrou a saída 13. O servidor foi iniciado com Java 21 e não conseguiu carregar componentes que exigem Java 25. O Neovim agora passa o caminho do JDK 25 já instalado somente ao launcher do JDTLS. O JDK 21 segue disponível como runtime do projeto, e o alvo Maven permanece em 21.

Em laboratório com rede desabilitada, o JDTLS importou o projeto e respondeu à consulta de símbolos com cache novo e com uma cópia do cache anterior. A compilação com `javac --release 21` e a execução no JDK 21 passaram. Os registros estão em `~/.local/state/nvim-jdtls-2026-12-13.M6d7HCa8`.

## Fundo próprio do Neovim

Por solicitação posterior, o fundo do editor passou a seguir a paleta do tema selecionado. O hook que removia o fundo foi desativado e as variantes Solarized Osaka passaram a usar seu fundo opaco. A escolha também foi reaplicada à sessão que estava aberta.

As 34 opções do seletor definiram uma cor de fundo no teste isolado. O Explorer acompanhou a troca entre Osaka e Tokyo Night, e a prévia, o cancelamento e a gravação do tema foram verificados. O registro e a cópia do hook anterior estão em `~/.local/state/nvim-fundo-2026-12-13.f7FeHux2`.

## Catálogo do seletor

O menu `:Temas` passou a exibir 28 opções após a retirada de Desert, Monokai Pro, Melange Dark, Oxocarbon Dark, Tokyo Night Moon e Tokyo Night Storm. Tokyo Night e Tokyo Night Night continuam disponíveis. O ajuste ficou no catálogo, preservando os plugins, o lockfile e a preferência salva.

O teste com Neovim isolado e os plugins locais verificou a lista, os dois fundos distintos nas prévias de Tokyo, o cancelamento e a gravação da escolha na cópia privada. O resultado está em `~/.local/state/nvim-temas-lista-2026-12-13.JufUyZkm/result-final.txt`. O comando e o atalho da sessão aberta foram recarregados com Gruvbox Original Hard ativo.

O catálogo passou para 21 opções. Gruvbox Original Hard ficou como única entrada da família Gruvbox. Synthwave '84 Delta foi adicionado ao lado do clássico como um esquema nativo do Neovim, com paleta baseada na variante Delta da extensão Synthwave84 0.3.0 do Zed, de DROO. O fundo do editor usa `#2b2233`.

O laboratório Bubblewrap `~/.local/state/nvim-temas-delta-2026-12-13.EMeOe2sD` verificou o catálogo, os callbacks de prévia e cancelamento, a gravação e a restauração do Delta ao reabrir, as capturas Python do Tree-sitter e a resolução automática da paleta da Lualine. O comando `:Temas` e o atalho foram recarregados na sessão aberta com Gruvbox Original Hard ativo. A preferência salva, o lockfile e o índice foram conferidos por hash.

Synthwave '84 High Contrast entrou como 22ª opção, com fundo `#1f1a2a` baseado na variante de mesmo nome da extensão do Zed. O laboratório `~/.local/state/nvim-temas-high-contrast-2026-12-13.lETzeFXD` verificou as prévias dos três Synthwave, a restauração do Delta ao cancelar, a paleta automática da Lualine e a persistência do High Contrast após confirmação e reinício. O seletor foi recarregado com o Delta ativo. Os hashes da preferência salva, do lockfile e do índice permaneceram iguais.
