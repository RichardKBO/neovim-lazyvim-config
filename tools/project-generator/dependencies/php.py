import json

from dependencies.common import options as filter_options, run


MANAGER = "composer require"


def installed(root):
    manifest = root / "composer.json"
    if not manifest.is_file():
        raise ValueError("Não encontrei composer.json no projeto.")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    return set(data.get("require", {})) | set(data.get("require-dev", {}))


def options(model, entries, present):
    return filter_options(model, entries, present)


def add(root, model, items):
    for development in (False, True):
        packages = list(dict.fromkeys(
            package
            for item in items if item["dev"] is development
            for package in item["package"]
        ))
        if packages:
            flags = ["--dev"] if development else []
            run(["composer", "require", "--no-interaction", *flags, *packages], root)
