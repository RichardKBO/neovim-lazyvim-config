import json
import shutil

from generators.common import run


def handles(model):
    return model.get("scaffold") == "composer"


def scaffold(project, model, name, assets):
    run(
        ["composer", "create-project", "--no-interaction", "--prefer-dist", "--no-install",
         model["package"], str(project), model["version"]],
        project.parent,
        timeout=180,
    )
    shutil.copytree(assets / "modelos" / "php" / "comum", project, dirs_exist_ok=True)
    shutil.copytree(assets / "modelos" / "php" / model["dir"], project, dirs_exist_ok=True)

    manifest = project / "composer.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    for package in model.get("requires", []):
        data.setdefault("require", {})[package] = model.get("required_version", model["version"])
    manifest.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")

    if model["dir"] == "laravel-api":
        bootstrap = project / "bootstrap" / "app.php"
        contents = bootstrap.read_text(encoding="utf-8")
        api_route = "        api: __DIR__.'/../routes/api.php',\n"
        if api_route not in contents:
            web_route = "        web: __DIR__.'/../routes/web.php',\n"
            if contents.count(web_route) != 1:
                raise ValueError("Não encontrei a configuração de rotas web esperada no Laravel.")
            bootstrap.write_text(contents.replace(web_route, web_route + api_route, 1), encoding="utf-8")
