import json

from generators.common import run


def handles(model):
    return model.get("scaffold") in {"vite", "next"}


def scaffold(project, model, name, assets):
    if model["scaffold"] == "vite":
        package = f"create-vite@{model['package_version']}"
        run(
            ["npm", "exec", "--yes", f"--package={package}", "--",
             "create-vite", project.name, "--template", model["template"],
             "--no-interactive", "--no-install"],
            project.parent,
        )
    else:
        package = f"create-next-app@{model['package_version']}"
        language_flag = "--ts" if model["language"] == "typescript" else "--js"
        run(
            ["npm", "exec", "--yes", f"--package={package}", "--",
             "create-next-app", project.name, language_flag, "--app", "--use-npm",
             "--yes", "--no-tailwind", "--eslint", "--no-src-dir", "--skip-install",
             "--disable-git", "--empty"],
            project.parent,
        )

    manifest = project / "package.json"
    package_json = json.loads(manifest.read_text(encoding="utf-8"))
    package_json["name"] = name.lower().replace("_", "-")
    if model["scaffold"] == "next":
        package_json["scripts"]["dev"] = "next dev --hostname 127.0.0.1"
        package_json["scripts"]["check"] = "next build"
    else:
        package_json["scripts"]["dev"] = "vite --host 127.0.0.1"
        package_json["scripts"]["check"] = package_json["scripts"]["build"]
    manifest.write_text(json.dumps(package_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
