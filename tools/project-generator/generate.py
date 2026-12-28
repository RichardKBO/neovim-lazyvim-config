"""Materializa os modelos locais sem restaurar dependências."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ASSETS = Path(__file__).resolve().parent
CATALOG = ASSETS / "catalogo.json"


def choose(language_id, model_id):
    for language in json.loads(CATALOG.read_text(encoding="utf-8")):
        if language["id"] == language_id:
            for model in language["models"]:
                if model["dir"] == model_id:
                    return language, model
    raise ValueError("Modelo indisponível para a linguagem escolhida.")


def substitute(project, language, name):
    identifier = re.sub(r"[-_]+", "_", name.lower()).rstrip("_")
    if language == "elixir" and identifier in {"bandit", "jason", "phoenix", "plug"}:
        identifier = "app_" + identifier
    if language == "dart" and identifier in {"args", "dart", "flutter", "lints", "test", "web"}:
        identifier = "app_" + identifier
    tokens = {
        "@PROJETO@": name.lower().replace("_", "-") if language in {"javascript", "typescript"} else name.lower(),
        "@MODULO@": "example.com/" + name.lower(),
        "@PACOTE@": identifier,
        "@APP@": identifier,
        "@MODULE@": "".join(part.capitalize() for part in identifier.split("_")),
    }
    for path in project.rglob("*"):
        if not path.is_file():
            continue
        try:
            with path.open(encoding="utf-8", newline="") as source:
                original = source.read()
        except UnicodeDecodeError:
            continue
        updated = original
        for token, value in tokens.items():
            updated = updated.replace(token, value)
        if updated != original:
            with path.open("w", encoding="utf-8", newline="") as destination:
                destination.write(updated)


def populate(project, language, model, name):
    models = ASSETS / "modelos" / language
    if language == "zig" and model["dir"] == "cli":
        project.mkdir()
        subprocess.run(["zig", "init"], cwd=project, check=True, stdout=sys.stderr, timeout=110)
        ignored = project / ".gitignore"
        if not ignored.exists():
            ignored.write_text(".zig-cache/\nzig-out/\n", encoding="utf-8")
    elif "dotnet" in model:
        project.mkdir()
        for filename in ("global.json", ".gitignore", ".editorconfig"):
            shutil.copy2(models / "cli" / filename, project / filename)
        namespace = "".join(part[0].upper() + part[1:] for part in re.split(r"[-_]+", name) if part)
        if namespace.casefold() in {"xunit", "worker"}:
            namespace += "App"
        subprocess.run(
            ["dotnet", "new", model["dotnet"], "--name", namespace, "--output", ".",
             "--no-restore", *model["args"]],
            cwd=project, check=True, stdout=sys.stderr, timeout=45,
        )
    else:
        for folder in (*model["bases"], model["dir"]):
            shutil.copytree(models / folder, project, dirs_exist_ok=True)
        if language == "elixir" and model["dir"] == "crud":
            name = "task_crud"
        substitute(project, language, name)


def generate(root, language, model, name):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}", name) or name.lower() == "node_modules":
        raise ValueError("Comece com uma letra e use até 80 letras, números, hífens ou sublinhados.")
    if not root.is_absolute():
        raise ValueError("A raiz dos projetos deve ser absoluta.")
    root = root.resolve()
    collection = root / language["label"]
    destination = collection / name
    if collection.is_symlink() or destination.exists() or destination.is_symlink():
        raise ValueError(f"O destino está ocupado ou é um link simbólico. {destination}")

    collection.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".nvim-projeto-", dir=collection) as temporary:
        project = Path(temporary) / (name if language["id"] == "zig" else "projeto")
        populate(project, language["id"], model, name)
        entry = model["entry"]
        if not (project / entry).is_file():
            raise ValueError(f"Arquivo de entrada ausente no modelo. {entry}")
        subprocess.run(["mv", "-T", "--no-clobber", "--", project, destination], check=True)
        if project.exists():
            raise ValueError(f"Já existe um projeto em {destination}.")
    return {"root": str(destination), "entry": str(destination / entry)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("language")
    parser.add_argument("model")
    parser.add_argument("name")
    options = parser.parse_args()
    language, model = choose(options.language, options.model)
    print(json.dumps(generate(options.root, language, model, options.name), ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
