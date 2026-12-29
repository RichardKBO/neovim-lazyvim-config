# Atualização do rust-analyzer no Neovim em 29/12/2026

O pacote gerenciado pelo Mason foi atualizado de `2026-12-21` para `2026-12-28`.
O recibo aponta para o release oficial do Mason Registry
`2026-12-29-irate-toad` e para `pkg:github/rust-lang/rust-analyzer@2026-12-28`.

O artefato Linux x86-64 GNU foi baixado do release oficial e validado pelo SHA-256
`2611c78a21cddfc3f7e8755783b1d984b81f4cf23f5cfec70a4f3a0378429578`. A cópia antiga
foi substituída no pacote Mason; o link `mason/bin/rust-analyzer` e o schema LSP foram
preservados. A configuração do rust-analyzer permaneceu inalterada.

A homologação usou Neovim 0.13.0, `-u NONE`, um projeto Rust mínimo e Bubblewrap sem
rede, com HOME/XDG/Cargo temporários, toolchain Rust somente leitura e o executável no
caminho real de `mason/bin`. O cliente LSP navegou de `Widget` em `src/main.rs` até sua
definição em `src/lib.rs`. Isso valida o executável e o cliente LSP nativo, não a
inicialização completa do LazyVim nem validação visual.

O Mason permaneceu com 25 pacotes; somente o executável e o recibo do `rust-analyzer`
foram atualizados. `lazy-lock.json`, `tema-atual.json`, os outros 24 pacotes e a
toolchain Rustup compartilhada não foram alterados. Este relatório é a única mudança
versionada resultante da atualização. O diretório temporário de teste e o backup da
versão substituída foram removidos após a validação.
