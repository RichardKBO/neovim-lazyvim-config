from generators.common import identifier, run


def handles(model):
    return model.get("scaffold") in {"dart", "flutter"}


def scaffold(project, model, name, assets):
    project_name = identifier(name)
    if project_name in {"args", "dart", "flutter", "lints", "test", "web"}:
        project_name = "app_" + project_name

    if model["scaffold"] == "flutter":
        run(
            ["flutter", "create", "--no-pub", "--project-name", project_name,
             *model.get("args", []), str(project)],
            project.parent,
        )
        return

    generated = project.parent / project_name
    run(
        ["dart", "create", "--no-pub", "--template", model["template"], str(generated)],
        project.parent,
    )
    if generated != project:
        generated.rename(project)
