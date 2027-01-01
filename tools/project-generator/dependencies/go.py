import re

from dependencies.common import options as filter_options, run


MANAGER = "go get"


def installed(root):
    manifest = root / "go.mod"
    if not manifest.is_file():
        raise ValueError("Não encontrei go.mod no projeto.")
    return set(re.findall(r"(?m)^\s*([^\s()]+)\s+v\d\S*", manifest.read_text(encoding="utf-8")))


def options(model, entries, present):
    return filter_options(model, entries, present)


def add(root, model, items):
    packages = [package for item in items for package in item["package"]]
    run(["go", "get", *packages], root)
