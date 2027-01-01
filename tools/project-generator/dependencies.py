"""Lista e adiciona dependências somente após confirmação explícita."""

import argparse
import importlib
import json
from pathlib import Path
import subprocess
import sys


ASSETS = Path(__file__).resolve().parent
sys.path.insert(0, str(ASSETS))
from generate import choose


def catalog(language):
    path = ASSETS / "languages" / language / "dependencias.json"
    if not path.is_file():
        raise ValueError(f"Não há catálogo de dependências para {language}.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return data.get("models"), data.get("packages", [])
    return None, data


def entries_for(language, model):
    scoped_models, entries = catalog(language)
    if scoped_models is not None and model not in scoped_models:
        return []
    if language == "typescript":
        _, javascript_entries = catalog("javascript")
        known = {item["id"] for item in javascript_entries}
        entries = [*javascript_entries, *(item for item in entries if item["id"] not in known)]
    return entries


def adapter_for(language):
    module = ASSETS / "dependencies" / f"{language}.py"
    if not module.is_file():
        raise ValueError(f"O adaptador de dependências para {language} ainda não está disponível.")
    return importlib.import_module(f"dependencies.{language}")


def available(root, language, model):
    choose(language, model)
    entries = entries_for(language, model)
    if not entries:
        return []
    adapter = adapter_for(language)
    installed = adapter.installed(root)
    items = adapter.options(model, entries, installed)
    for item in items:
        item["manager"] = adapter.MANAGER
    return items


def add(root, language, model, ids, confirmed):
    if not confirmed:
        raise ValueError("A adição foi bloqueada: confirme explicitamente a execução do gerenciador.")
    items = available(root, language, model)
    indexed = {item["id"]: item for item in items}
    selected_ids = ids.split(",") if ids else []
    if not selected_ids or len(selected_ids) != len(set(selected_ids)):
        raise ValueError("Seleção de dependências vazia ou duplicada.")
    if any(item_id not in indexed for item_id in selected_ids):
        raise ValueError("Uma dependência selecionada não é compatível ou já está presente no projeto.")
    adapter = adapter_for(language)
    tracked = {
        "csharp": ("*.csproj", "packages.lock.json"),
        "dart": ("pubspec.yaml", "pubspec.lock"),
        "elixir": ("mix.exs", "mix.lock"),
        "go": ("go.mod", "go.sum"),
        "java": ("pom.xml",),
        "javascript": ("package.json", "package-lock.json", "npm-shrinkwrap.json"),
        "kotlin": ("build.gradle.kts", "gradle.lockfile"),
        "php": ("composer.json", "composer.lock"),
        "python": ("pyproject.toml", "uv.lock"),
        "ruby": ("Gemfile", "Gemfile.lock"),
        "rust": ("Cargo.toml", "Cargo.lock"),
        "swift": ("Package.swift", "Package.resolved"),
        "typescript": ("package.json", "package-lock.json", "npm-shrinkwrap.json"),
    }.get(language, ())
    before = {
        path: path.read_bytes()
        for pattern in tracked
        for path in root.glob(pattern)
        if path.is_file()
    }
    try:
        adapter.add(root, model, [indexed[item_id] for item_id in selected_ids])
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        changed = [
            path.name for path, content in before.items()
            if not path.is_file() or path.read_bytes() != content
        ]
        for pattern in tracked:
            for path in root.glob(pattern):
                if path.is_file() and (path not in before or path.read_bytes() != before[path]):
                    changed.append(path.name)
        if changed:
            raise RuntimeError(
                f"{error}\nO gerenciador pode ter alterado: {', '.join(sorted(set(changed)))}. "
                "Revise esses arquivos antes de tentar novamente."
            ) from error
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    listing = subparsers.add_parser("list")
    listing.add_argument("root", type=Path)
    listing.add_argument("language")
    listing.add_argument("model")
    adding = subparsers.add_parser("add")
    adding.add_argument("root", type=Path)
    adding.add_argument("language")
    adding.add_argument("model")
    adding.add_argument("ids")
    adding.add_argument("--confirm", action="store_true")
    options = parser.parse_args()
    root = options.root
    if not root.is_dir() or root.is_symlink():
        raise ValueError("A pasta do projeto não existe ou é um link simbólico.")
    root = root.resolve()
    if options.action == "list":
        print(json.dumps(available(root, options.language, options.model), ensure_ascii=False))
    else:
        add(root, options.language, options.model, options.ids, options.confirm)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
