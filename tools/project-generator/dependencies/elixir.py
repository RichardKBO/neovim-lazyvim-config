import json
from pathlib import Path
import re
import subprocess
from urllib.request import urlopen

from dependencies.common import options as filter_options, run


MANAGER = "mix deps.get"


def installed(root):
    manifest = root / "mix.exs"
    if not manifest.is_file():
        raise ValueError("Não encontrei mix.exs no projeto.")
    source = manifest.read_text(encoding="utf-8")
    return set(re.findall(r'\{\s*:([a-z][a-z0-9_]*),\s*(?:"|\[|[a-z_]+:)', source))


def options(model, entries, present):
    return filter_options(model, entries, present)


def latest_version(package):
    with urlopen(f"https://hex.pm/api/packages/{package}", timeout=12) as response:
        version = json.load(response)["latest_stable_version"]
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"Não encontrei uma versão estável no Hex para {package}.")
    parts = version.split(".")
    return version if parts[0] == "0" else ".".join(parts[:2])


def updated_manifest(source, items):
    block = re.search(r"(?m)^([ \t]*)defp?\s+deps(?:\(\))?\s+do\s*\n[ \t]*\[", source)
    if block is None:
        raise ValueError("O mix.exs não declara dependências em defp deps.")
    indent = block.group(1) + "    "
    rows = []
    for item in items:
        package = item["package"][0]
        version = latest_version(package)
        scope = ", only: :test" if item["dev"] else ""
        rows.append(f'{indent}{{:{package}, "~> {version}"{scope}}},')
    suffix = source[block.end():]
    separator = "" if suffix.startswith("\n") else "\n" + block.group(1) + "  "
    return source[:block.end()] + "\n" + "\n".join(rows) + separator + suffix


def add(root, model, items):
    manifest = root / "mix.exs"
    original = manifest.read_text(encoding="utf-8")
    updated = updated_manifest(original, items)
    if manifest.read_text(encoding="utf-8") != original:
        raise ValueError("mix.exs mudou durante a seleção; nenhuma dependência foi adicionada.")
    manifest.write_text(updated, encoding="utf-8")
    try:
        run(["mix", "deps.get"], root)
    except (OSError, subprocess.SubprocessError):
        if manifest.read_text(encoding="utf-8") == updated:
            manifest.write_text(original, encoding="utf-8")
        raise
