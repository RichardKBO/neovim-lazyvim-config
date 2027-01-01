import re

from dependencies.common import options as filter_options, run


MANAGER = "dart/flutter pub add"


def installed(root):
    manifest = root / "pubspec.yaml"
    if not manifest.is_file():
        raise ValueError("Não encontrei pubspec.yaml no projeto.")
    return set(re.findall(r"(?m)^\s{2}([A-Za-z0-9_]+)\s*:", manifest.read_text(encoding="utf-8")))


def options(model, entries, present):
    return filter_options(model, entries, present)


def add(root, model, items):
    manifest = (root / "pubspec.yaml").read_text(encoding="utf-8")
    executable = "flutter" if re.search(r"(?m)^\s{2}flutter\s*:", manifest) else "dart"
    for development in (False, True):
        packages = [
            ("dev:" if development else "") + package
            for item in items if item["dev"] is development
            for package in item["package"]
        ]
        if packages:
            run([executable, "pub", "add", *packages], root)
