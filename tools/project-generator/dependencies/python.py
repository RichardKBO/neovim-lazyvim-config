import re
import tomllib

from dependencies.common import options as filter_options, run


MANAGER = "uv add"


def normalize(name):
    return re.sub(r"[-_.]+", "-", name.lower())


def installed(root):
    manifest = root / "pyproject.toml"
    if not manifest.is_file():
        raise ValueError("Não encontrei pyproject.toml no projeto.")
    data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    dependencies = list(data.get("project", {}).get("dependencies", []))
    dependencies.extend(
        package
        for group in data.get("dependency-groups", {}).values()
        for package in group
    )
    return {
        normalize(match.group(1))
        for dependency in dependencies
        if isinstance(dependency, str)
        if (match := re.match(r"\s*([A-Za-z0-9_.-]+)", dependency))
    }


def options(model, entries, present):
    normalized = {normalize(package) for package in present}
    filtered = filter_options(model, entries, normalized)
    return [
        item for item in filtered
        if not all(normalize(package.partition("[")[0]) in normalized for package in item["package"])
    ]


def add(root, model, items):
    for development in (False, True):
        packages = list(dict.fromkeys(
            package
            for item in items if item["dev"] is development
            for package in item["package"]
        ))
        if packages:
            flags = ["--dev"] if development else []
            run(["uv", "add", *flags, *packages], root)
