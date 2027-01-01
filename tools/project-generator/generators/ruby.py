import shutil

from generators.common import identifier, run


def handles(model):
    return model.get("scaffold") == "rails"


def scaffold(project, model, name, assets):
    version = model["rails_version"]
    app = "app_" + identifier(name)
    api = model["dir"] == "rails"
    flags = ["--api", "--skip-active-record"] if api else [
        "--database=sqlite3", "--skip-javascript", "--skip-hotwire",
    ]
    run(
        ["rails", f"_{version}_", "new", str(project), "--name", app,
         "--skip-git", "--skip-docker", "--skip-ci", "--skip-kamal",
         "--skip-thruster", "--skip-solid", "--skip-bundle", *flags],
        project.parent,
        timeout=180,
    )
    shutil.copytree(assets / "modelos" / "ruby" / "rails", project, dirs_exist_ok=True)
    routes = project / "config" / "routes.rb"
    contents = routes.read_text(encoding="utf-8")
    marker = "Rails.application.routes.draw do\n"
    if marker not in contents:
        raise ValueError("Não encontrei o arquivo de rotas esperado no Rails.")
    additions = '  get "/health", to: "health#show"\n'
    if not api:
        shutil.copytree(assets / "modelos" / "ruby" / "rails-web", project, dirs_exist_ok=True)
        additions += '  root "home#index"\n'
    routes.write_text(contents.replace(marker, marker + additions, 1), encoding="utf-8")
