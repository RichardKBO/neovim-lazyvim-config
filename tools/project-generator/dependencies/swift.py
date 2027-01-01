import json
import subprocess

from dependencies.common import options as filter_options, run


MANAGER = "SwiftPM resolve"


def package(root):
    return json.loads(subprocess.check_output(
        ["swift", "package", "--package-path", str(root), "dump-package"],
        cwd=root,
        text=True,
        timeout=30,
    ))


def installed(root):
    definition = package(root)
    identities = {
        item["identity"]
        for dependency in definition["dependencies"]
        for values in dependency.values()
        for item in values
        if "identity" in item
    }
    products = {
        dependency["product"][0]
        for target in definition["targets"]
        for dependency in target["dependencies"]
        if "product" in dependency and dependency["product"]
    }
    return identities | products


def options(model, entries, present):
    return filter_options(model, entries, present)


def add(root, model, items):
    definition = package(root)
    targets = [
        target for target in definition["targets"]
        if target["type"] in {"regular", "executable"}
    ]
    if len(targets) != 1:
        raise ValueError("Selecione um projeto Swift com exatamente um target executável ou regular.")
    target = targets[0]["name"]
    manifest = root / "Package.swift"
    original = manifest.read_bytes()
    command = ["swift", "package", "--package-path", str(root)]
    prepared = None
    try:
        for item in items:
            for repository, version, product in item["products"]:
                identity = repository.rsplit("/", 1)[-1]
                if identity not in installed(root):
                    run([
                        *command, "add-dependency",
                        f"https://github.com/{repository}.git", "--from", version,
                    ], root)
                run([
                    *command, "add-target-dependency", product, target,
                    "--package", identity,
                ], root)
        prepared = manifest.read_bytes()
        run([*command, "resolve"], root)
    except (OSError, subprocess.SubprocessError):
        current = manifest.read_bytes()
        if prepared is not None and current == prepared:
            manifest.write_bytes(original)
        elif current != original:
            raise RuntimeError("Package.swift mudou durante a falha; foi preservado para revisão.")
        raise
