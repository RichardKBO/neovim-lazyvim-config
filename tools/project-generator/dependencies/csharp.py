import xml.etree.ElementTree as ET

from dependencies.common import options as filter_options, run


MANAGER = "dotnet add package"


def manifests(root):
    return sorted(
        path for path in root.rglob("*.csproj")
        if not {".git", "bin", "obj"}.intersection(path.parts)
    )


def installed(root):
    names = set()
    for manifest in manifests(root):
        document = ET.parse(manifest)
        for item in document.iter():
            if item.tag.rsplit("}", 1)[-1] == "PackageReference":
                name = item.get("Include") or item.get("Update")
                if name:
                    names.add(name)
    return names


def options(model, entries, present):
    return filter_options(model, entries, present)


def add(root, model, items):
    projects = manifests(root)
    if not projects:
        raise ValueError("Não encontrei um arquivo .csproj na raiz do projeto.")
    manifest = next((path for path in projects if not path.stem.endswith(".Client")), projects[0])
    for item in items:
        for package in item["package"]:
            run(["dotnet", "add", str(manifest), "package", package], root)
