import tomllib

from dependencies.common import options as filter_options, run


MANAGER = "cargo add"


def installed(root):
    manifest = root / "Cargo.toml"
    if not manifest.is_file():
        raise ValueError("Não encontrei Cargo.toml no projeto.")
    data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    return {
        details.get("package", name) if isinstance(details, dict) else name
        for section in ("dependencies", "dev-dependencies")
        for name, details in data.get(section, {}).items()
    }


def options(model, entries, present):
    frameworks = {"axum", "actix-web"} & present
    compatible = [
        item for item in entries
        if not item.get("frameworks") or frameworks.intersection(item["frameworks"])
    ]
    return filter_options(model, compatible, present)


def add(root, model, items):
    manifest = root / "Cargo.toml"
    for development in (False, True):
        selected = [item for item in items if item["dev"] is development]
        if not selected:
            continue
        command = ["cargo", "add", "--manifest-path", str(manifest)]
        if development:
            command.append("--dev")
        packages = [item["crate"] or item["id"] for item in selected]
        features = [
            f"{item['crate'] or item['id']}/{feature}"
            for item in selected for feature in item["features"]
        ]
        if features:
            command.extend(["--features", ",".join(features)])
        run([*command, *packages], root)
