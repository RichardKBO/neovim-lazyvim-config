import json

from dependencies.common import options as filter_options, run


MANAGER = "npm install"


def installed(root):
    manifest = root / "package.json"
    if not manifest.is_file():
        raise ValueError("Não encontrei package.json no projeto.")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    names = set()
    for section in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        names.update(data.get(section, {}))
    return names


def options(model, entries, present):
    frontend = bool({"react", "vue", "svelte", "vite"} & present) or model == "site"
    server = not frontend or bool({"next", "express", "fastify"} & present)
    filtered = []
    for item in filter_options(model, entries, present):
        source = next(entry for entry in entries if entry["id"] == item["id"])
        if source.get("server") and not server:
            continue
        filtered.append(item)
    return filtered


def add(root, model, items):
    for development in (False, True):
        packages = list(dict.fromkeys(
            package
            for item in items if item["dev"] is development
            for package in item["package"]
        ))
        if packages:
            flags = ["--save-dev"] if development else ["--save-prod"]
            run(["npm", "install", *flags, "--no-fund", "--no-audit", *packages], root)
