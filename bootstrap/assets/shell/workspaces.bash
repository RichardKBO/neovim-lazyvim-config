# Bash functions; source explicitly after review. No project generators or mkdir.
_nvim_workspace() {
  local workspace_dir="$1"
  case "$workspace_dir" in /*) ;; *) printf '%s\n' 'Workspace root must be absolute.' >&2; return 2 ;; esac
  case "/$workspace_dir/" in */../*|*/./*) printf '%s\n' 'Unsafe workspace path.' >&2; return 2 ;; esac
  if [[ ! -d "$workspace_dir" ]]; then
    printf '%s\n' 'Workspace absent: restore projects before opening it.' >&2
    return 1
  fi
  cd -- "$workspace_dir" || return
  nvim .
}
cpp-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/C++" "$@"; }
python-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/Python" "$@"; }
java-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/Java" "$@"; }
ruby-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/Ruby" "$@"; }
rust-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/Rust" "$@"; }
go-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/Go" "$@"; }
kotlin-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/Kotlin" "$@"; }
cs-nvim() { _nvim_workspace "${NVIM_RIDER_ROOT:-$HOME/RiderProjects}" "$@"; }
php-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/PhP" "$@"; }
swift-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/Swift" "$@"; }
ts-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/TypeScript" "$@"; }
html-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/HTML" "$@"; }
css-nvim() { _nvim_workspace "${NVIM_PROJECTS_ROOT:-$HOME/Projetos}/CSS" "$@"; }
sql-nvim() { _nvim_workspace "${NVIM_SQL_ROOT:-$HOME/Projetos/SQL}" "$@"; }
nvim-sqlite() { _nvim_workspace "${NVIM_SQL_ROOT:-$HOME/Projetos/SQL}/SQLite" "$@"; }
nvim-mysql() { _nvim_workspace "${NVIM_SQL_ROOT:-$HOME/Projetos/SQL}/MySQL" "$@"; }
