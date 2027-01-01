"""Materializa os modelos locais sem restaurar dependências."""

import argparse
import importlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ASSETS = Path(__file__).resolve().parent
CATALOG = ASSETS / "catalogo.json"
sys.path.insert(0, str(ASSETS))


def languages():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    indexed = {language["id"]: language for language in catalog}
    for path in sorted((ASSETS / "languages").glob("*/catalogo.json")):
        extension = json.loads(path.read_text(encoding="utf-8"))
        language = indexed.get(extension["id"])
        if language is None:
            indexed[extension["id"]] = extension
            catalog.append(extension)
            continue
        models = {model["dir"] for model in language["models"]}
        language["models"].extend(model for model in extension["models"] if model["dir"] not in models)
    return catalog


def choose(language_id, model_id):
    for language in languages():
        if language["id"] == language_id:
            for model in language["models"]:
                if model["dir"] == model_id:
                    return language, model
    raise ValueError("Modelo indisponível para a linguagem escolhida.")


def substitute(project, language, name):
    identifier = re.sub(r"[-_]+", "_", name.lower()).rstrip("_")
    if language == "elixir" and identifier in {"bandit", "jason", "phoenix", "phoenix_html", "phoenix_live_view", "plug"}:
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


def adapter_for(language):
    module = ASSETS / "generators" / f"{language}.py"
    return importlib.import_module(f"generators.{language}") if module.is_file() else None


def populate(project, language, model, name):
    models = ASSETS / "modelos" / language
    adapter = adapter_for(language)
    if language == "zig" and model["dir"] == "cli":
        project.mkdir()
        subprocess.run(["zig", "init"], cwd=project, check=True, stdout=sys.stderr, timeout=110)
        ignored = project / ".gitignore"
        if not ignored.exists():
            ignored.write_text(".zig-cache/\nzig-out/\n", encoding="utf-8")
    elif adapter and adapter.handles(model):
        adapter.scaffold(project, model, name, ASSETS)
    else:
        for folder in (*model.get("bases", []), model["dir"]):
            shutil.copytree(models / folder, project, dirs_exist_ok=True)
        if language == "elixir" and model["dir"] == "crud":
            name = "task_crud"
        substitute(project, language, name)
    if adapter and hasattr(adapter, "postprocess"):
        adapter.postprocess(project, model, name)


def entry_path(language, model, name, project):
    entry = model["entry"]
    identifier = re.sub(r"[-_]+", "_", name.lower()).rstrip("_")
    if language == "elixir" and identifier in {"bandit", "jason", "phoenix", "phoenix_html", "phoenix_live_view", "plug"}:
        identifier = "app_" + identifier
    if language == "dart" and identifier in {"args", "dart", "flutter", "lints", "test", "web"}:
        identifier = "app_" + identifier
    replacements = {
        "@APP@": identifier,
        "@PACOTE@": identifier,
    }
    for token, value in replacements.items():
        entry = entry.replace(token, value)
    adapter = adapter_for(language)
    if adapter and hasattr(adapter, "entry_path"):
        entry = adapter.entry_path(entry, model, name, project)
    return entry


def generate(root, language, model, name, allow_external_scaffold=False):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}", name) or name.lower() == "node_modules":
        raise ValueError("Comece com uma letra e use até 80 letras, números, hífens ou sublinhados.")
    if not root.is_absolute():
        raise ValueError("A raiz dos projetos deve ser absoluta.")
    root = root.resolve()
    collection = root / language["label"]
    destination = collection / name
    if collection.is_symlink() or destination.exists() or destination.is_symlink():
        raise ValueError(f"O destino está ocupado ou é um link simbólico. {destination}")
    if model.get("external_scaffold") and not allow_external_scaffold:
        raise ValueError("Este modelo exige confirmação para acessar a rede ou alterar o cache de ferramentas.")

    collection.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".nvim-projeto-", dir=collection) as temporary:
        project = Path(temporary) / (name if language["id"] == "zig" else "projeto")
        populate(project, language["id"], model, name)
        entry = entry_path(language["id"], model, name, project)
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
    parser.add_argument("--allow-external-scaffold", action="store_true")
    options = parser.parse_args()
    language, model = choose(options.language, options.model)
    print(json.dumps(
        generate(options.root, language, model, options.name, options.allow_external_scaffold),
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
