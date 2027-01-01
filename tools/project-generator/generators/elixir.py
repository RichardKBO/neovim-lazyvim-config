from generators.common import identifier, run


def handles(model):
    return model.get("scaffold") == "phoenix"


def scaffold(project, model, name, assets):
    app = identifier(name)
    if app in {"bandit", "jason", "phoenix", "phoenix_html", "phoenix_live_view", "plug"}:
        app = "app_" + app
    module = "".join(part.capitalize() for part in app.split("_"))
    api = model["dir"] == "phoenix"
    flags = ["--no-assets", "--no-html", "--no-gettext", "--no-dashboard"] if api else []
    run(
        ["mix", "phx.new", str(project), "--app", app, "--module", module,
         "--no-ecto", "--no-mailer", "--no-install", "--no-version-check", *flags],
        project.parent,
        timeout=120,
    )
    router = project / model["entry"].replace("@APP@", app)
    contents = router.read_text(encoding="utf-8")
    if api:
        pipeline = "    pipe_through :api\n"
        if pipeline not in contents:
            raise ValueError("O modelo Phoenix não contém as rotas de API esperadas.")
        router.write_text(
            contents.replace(pipeline, pipeline + '    get "/health", HealthController, :show\n', 1),
            encoding="utf-8",
        )
        controller = project / "lib" / f"{app}_web" / "controllers" / "health_controller.ex"
        controller.parent.mkdir(parents=True, exist_ok=True)
        controller.write_text(
            f'defmodule {module}Web.HealthController do\n'
            f'  use {module}Web, :controller\n\n'
            '  def show(conn, _params), do: json(conn, %{status: "ok"})\n'
            'end\n',
            encoding="utf-8",
        )
        return

    pipeline = "    pipe_through :browser\n"
    if pipeline not in contents:
        raise ValueError("O modelo Phoenix não contém as rotas do navegador.")
    router.write_text(
        contents.replace(pipeline, pipeline + '    live "/counter", CounterLive\n', 1),
        encoding="utf-8",
    )
    overlay = assets / "modelos" / "elixir" / "phoenix-live"
    for source, destination in (
        ("counter_live.ex", f"lib/{app}_web/live/counter_live.ex"),
        ("counter_live_test.exs", f"test/{app}_web/live/counter_live_test.exs"),
    ):
        target = project / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        text = (overlay / source).read_text(encoding="utf-8")
        target.write_text(text.replace("@MODULE@", module), encoding="utf-8")
