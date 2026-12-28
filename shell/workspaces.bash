# Atalhos Bash para a árvore de projetos do Neovim.
_nvim_workspace() {
  local workspace_dir="$1"
  shift
  case "$workspace_dir" in
    /*) ;;
    *) printf '%s\n' 'A raiz dos projetos deve ser absoluta.' >&2; return 2 ;;
  esac
  if [[ ! -d "$workspace_dir" ]]; then
    printf 'Pasta de projetos ausente: %s\n' "$workspace_dir" >&2
    return 1
  fi
  builtin cd -- "$workspace_dir" || return
  nvim . "$@"
}

_nvim_project() {
  local language="$1"
  shift
  _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/nvim/Projetos}/$language" "$@"
}

nvim-projetos() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/nvim/Projetos}" "$@"; }
c-nvim() { _nvim_project C "$@"; }
cpp-nvim() { _nvim_project 'C++' "$@"; }
cc-nvim() { cpp-nvim "$@"; }
cxx-nvim() { cpp-nvim "$@"; }
python-nvim() { _nvim_project Python "$@"; }
py-nvim() { python-nvim "$@"; }
java-nvim() { _nvim_project Java "$@"; }
ruby-nvim() { _nvim_project Ruby "$@"; }
rb-nvim() { ruby-nvim "$@"; }
rust-nvim() { _nvim_project Rust "$@"; }
rs-nvim() { rust-nvim "$@"; }
go-nvim() { _nvim_project Go "$@"; }
kotlin-nvim() { _nvim_project Kotlin "$@"; }
kt-nvim() { kotlin-nvim "$@"; }
cs-nvim() { _nvim_workspace "${NVIM_RIDER_ROOT:-${NVIM_PROJECTS_ROOT:-$HOME/nvim/Projetos}/CSharp}" "$@"; }
csharp-nvim() { cs-nvim "$@"; }
php-nvim() { _nvim_project PHP "$@"; }
swift-nvim() { _nvim_project Swift "$@"; }
typescript-nvim() { _nvim_project TypeScript "$@"; }
ts-nvim() { typescript-nvim "$@"; }
javascript-nvim() { _nvim_project JavaScript "$@"; }
js-nvim() { javascript-nvim "$@"; }
html-nvim() { _nvim_project HTML "$@"; }
css-nvim() { _nvim_project CSS "$@"; }
lua-nvim() { _nvim_project Lua "$@"; }
json-nvim() { _nvim_project JSON "$@"; }
dart-nvim() { _nvim_project Dart "$@"; }
elixir-nvim() { _nvim_project Elixir "$@"; }
zig-nvim() { _nvim_project Zig "$@"; }
sql-nvim() { _nvim_workspace "${NVIM_SQL_ROOT:-${NVIM_PROJECTS_ROOT:-$HOME/nvim/Projetos}/SQL}" "$@"; }
nvim-sqlite() { _nvim_workspace "${NVIM_SQL_ROOT:-${NVIM_PROJECTS_ROOT:-$HOME/nvim/Projetos}/SQL}/SQLite" "$@"; }
nvim-mysql() { _nvim_workspace "${NVIM_SQL_ROOT:-${NVIM_PROJECTS_ROOT:-$HOME/nvim/Projetos}/SQL}/MySQL" "$@"; }
