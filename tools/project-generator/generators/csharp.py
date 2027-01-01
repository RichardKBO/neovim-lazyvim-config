import re
import shutil
import subprocess
import sys
from pathlib import Path

from generators.common import run


def handles(model):
    return model.get("scaffold") == "dotnet" or "dotnet" in model


def scaffold(project, model, name, assets):
    project.mkdir()
    common = assets / "modelos" / "csharp" / "cli"
    for filename in ("global.json", ".gitignore", ".editorconfig"):
        source = common / filename
        if source.is_file():
            shutil.copy2(source, project / filename)

    template = model.get("template", model.get("dotnet"))
    namespace = "".join(part[0].upper() + part[1:] for part in re.split(r"[-_]+", name) if part)
    if template == "xunit" and namespace.casefold() == "xunit":
        namespace += "Tests"
    if template == "worker" and namespace == "Worker":
        namespace += "App"

    template_package = model.get("template_package")
    if template_package:
        installed = subprocess.run(
            ["dotnet", "new", "list", template],
            cwd=project.parent,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30,
        )
        if installed.returncode != 0 or template not in installed.stdout:
            run(["dotnet", "new", "install", template_package], project.parent, timeout=120)
    run(
        ["dotnet", "new", template, "--name", namespace, "--output", ".",
         "--no-restore", *model.get("args", [])],
        project,
        timeout=60,
    )


def entry_path(entry, model, name, project):
    template = model.get("template", model.get("dotnet"))
    if template == "blazor" and not (project / entry).is_file():
        namespace = "".join(part[0].upper() + part[1:] for part in re.split(r"[-_]+", name) if part)
        return (Path(namespace) / entry).as_posix()
    return entry
