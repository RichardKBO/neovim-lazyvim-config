# Atualizações do Mason em 13/12/2026

O print das 17h06 mostrava dez atualizações na instalação do Mason em `~/nvim/dados/mason`. As versões do print foram preparadas em um diretório privado, com as origens e os hashes conferidos. A validação usou Neovim 0.12.6 em Bubblewrap com rede bloqueada. A sessão aberta confirmou as dez versões instaladas após a troca.

| Pacote | Anterior | Instalado | Verificação |
|---|---|---|---|
| goimports | v0.52.0 | v0.54.0 | Compilado com Go 1.27.5, módulo conferido no Go checksum database e inclusão de import validada. |
| golangci-lint | v2.15.0 | v2.16.0 | O CRUD Go produziu os mesmos cinco diagnósticos e o mesmo código de saída nas duas versões. |
| jdtls | v1.63.0 | v1.64.0 | Inicialização no JDK 25, consulta de símbolos e navegação entre arquivos. |
| js-debug-adapter | v1.140.0 | v1.151.0 | O depurador TypeScript parou no breakpoint e continuou até a saída com Node 26.13.1 e TSX local. |
| ktlint | 1.8.0 | 2.0.0 | Formatação e análise pela CLI no JDK 21. Os argumentos do Conform mantiveram o código formatado no stdout e o resumo no stderr. |
| neocmakelsp | v0.11.2 | v0.12.0 | Hover de `project` e consulta de símbolos. |
| ruff | 0.17.1 | 0.17.7 | Diagnóstico F401 pela CLI e pelo servidor, formatação pela CLI e navegação do Pyright com ambos conectados. |
| rust-analyzer | 2026-10-19 | 2026-12-07 | Navegação para `TaskService` e consulta do tipo genérico usando o binário do Mason. |
| shfmt | v3.14.1 | v3.15.0 | Formatação de um script com o recuo solicitado. |
| tree-sitter-cli | v0.27.1 | v0.27.2 | Geração e compilação de uma gramática ABI 15, carregada e usada pelo Neovim. |

A receita do JDTLS apontava para um arquivo de outubro que retornava 404 para a versão 1.64.0. A instalação usou o artefato oficial `jdt-language-server-1.64.0-202612071418.tar.gz`, com SHA-256 `3621cbc4649c676873676bfde8bcf07bf3ed08da19e04bd98ab8aff5debdf6fd`. O Lombok 1.18.48 tinha o mesmo hash da instalação anterior. A correção da receita ficou no laboratório. O JDK 21 dos projetos foi preservado, e a falha preexistente nos bundles de teste Java continuou presente.

O teste inicial do depurador falhou nas duas versões. A captura direta do adaptador mostrou `EINVAL` ao criar um socket Unix em um caminho temporário longo. Com `/tmp` privado e caminho curto, o breakpoint e a continuação passaram no pacote novo, inclusive após a instalação. O Pyright e o Ruff também foram verificados juntos na instalação final.

O registro Mason, o `lazy-lock.json`, a preferência de tema, o índice Git e os 47 parsers instalados foram preservados. A limpeza posterior removeu as cópias dos dez pacotes substituídos, os downloads, as extrações e os caches do laboratório. A instalação mantém 25 pacotes. Os hashes, logs, resultados e recibos antigos estão em `~/.local/state/nvim-mason-update-2026-12-13.G7H4Y39N`.
