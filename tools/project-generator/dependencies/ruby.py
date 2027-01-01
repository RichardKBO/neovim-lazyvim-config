import re

from dependencies.common import options as filter_options, run


MANAGER = "bundle add"


def installed(root):
    manifest = root / "Gemfile"
    if not manifest.is_file():
        raise ValueError("Não encontrei Gemfile no projeto.")
    return set(re.findall(r"(?m)^\s*gem\s*\(?\s*['\"]([^'\"]+)['\"]", manifest.read_text(encoding="utf-8")))


def options(model, entries, present):
    return filter_options(model, entries, present)


def add(root, model, items):
    for item in items:
        for package in item["package"]:
            flags = ["--group", "development,test"] if item["dev"] else []
            run(["bundle", "add", package, *flags], root)
