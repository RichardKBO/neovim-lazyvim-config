import keyword
import shutil


def handles(model):
    return model.get("scaffold") == "django"


def package_name(name):
    value = name.lower().replace("-", "_")
    return "app_" + value if keyword.iskeyword(value) else value


def scaffold(project, model, name, assets):
    package = package_name(name)
    overlay = assets / "modelos" / "python" / model["dir"]
    shutil.copytree(overlay, project, dirs_exist_ok=True)
    common = assets / "modelos" / "python" / "comum"
    shutil.copytree(common, project, dirs_exist_ok=True)

    (project / "manage.py").write_text(
        "#!/usr/bin/env python\n"
        "import os\n"
        "import sys\n\n"
        "if __name__ == \"__main__\":\n"
        f"    os.environ.setdefault(\"DJANGO_SETTINGS_MODULE\", \"{package}.settings\")\n"
        "    from django.core.management import execute_from_command_line\n\n"
        "    execute_from_command_line(sys.argv)\n",
        encoding="utf-8",
    )
    config = project / package
    config.mkdir(parents=True, exist_ok=True)
    (config / "__init__.py").write_text("", encoding="utf-8")
    (config / "settings.py").write_text(
        "import os\n"
        "from pathlib import Path\n\n"
        "BASE_DIR = Path(__file__).resolve().parent.parent\n"
        "SECRET_KEY = os.environ.get(\"DJANGO_SECRET_KEY\", \"local-development-only\")\n"
        "DEBUG = True\n"
        "ALLOWED_HOSTS = [\"localhost\", \"127.0.0.1\"]\n"
        "INSTALLED_APPS = [\n"
        "    \"django.contrib.admin\",\n"
        "    \"django.contrib.auth\",\n"
        "    \"django.contrib.contenttypes\",\n"
        "    \"django.contrib.sessions\",\n"
        "    \"django.contrib.messages\",\n"
        "    \"django.contrib.staticfiles\",\n"
        + ("    \"rest_framework\",\n" if model.get("django_rest") else "")
        + "]\n"
        "MIDDLEWARE = [\n"
        "    \"django.middleware.security.SecurityMiddleware\",\n"
        "    \"django.contrib.sessions.middleware.SessionMiddleware\",\n"
        "    \"django.middleware.common.CommonMiddleware\",\n"
        "    \"django.middleware.csrf.CsrfViewMiddleware\",\n"
        "    \"django.contrib.auth.middleware.AuthenticationMiddleware\",\n"
        "    \"django.contrib.messages.middleware.MessageMiddleware\",\n"
        "    \"django.middleware.clickjacking.XFrameOptionsMiddleware\",\n"
        "]\n"
        f"ROOT_URLCONF = \"{package}.urls\"\n"
        "TEMPLATES = [{\n"
        "    \"BACKEND\": \"django.template.backends.django.DjangoTemplates\",\n"
        "    \"DIRS\": [],\n"
        "    \"APP_DIRS\": True,\n"
        "    \"OPTIONS\": {\"context_processors\": [\n"
        "        \"django.template.context_processors.request\",\n"
        "        \"django.contrib.auth.context_processors.auth\",\n"
        "        \"django.contrib.messages.context_processors.messages\",\n"
        "    ]},\n"
        "}]\n"
        f"WSGI_APPLICATION = \"{package}.wsgi.application\"\n"
        f"ASGI_APPLICATION = \"{package}.asgi.application\"\n"
        "DATABASES = {\"default\": {\"ENGINE\": \"django.db.backends.sqlite3\", "
        "\"NAME\": BASE_DIR / \"db.sqlite3\"}}\n"
        "LANGUAGE_CODE = \"pt-br\"\n"
        "TIME_ZONE = \"UTC\"\n"
        "USE_I18N = True\n"
        "USE_TZ = True\n"
        "STATIC_URL = \"static/\"\n"
        "DEFAULT_AUTO_FIELD = \"django.db.models.BigAutoField\"\n",
        encoding="utf-8",
    )

    if model.get("django_rest"):
        (config / "urls.py").write_text(
            "from django.contrib import admin\n"
            "from django.urls import include, path\n\n"
            "urlpatterns = [\n"
            "    path(\"admin/\", admin.site.urls),\n"
            "    path(\"\", include(\"api_urls\")),\n"
            "]\n",
            encoding="utf-8",
        )
    else:
        shutil.copy2(overlay / "home_urls.py", config / "urls.py")
    (config / "wsgi.py").write_text(
        "import os\n"
        "from django.core.wsgi import get_wsgi_application\n\n"
        f"os.environ.setdefault(\"DJANGO_SETTINGS_MODULE\", \"{package}.settings\")\n"
        "application = get_wsgi_application()\n",
        encoding="utf-8",
    )
    (config / "asgi.py").write_text(
        "import os\n"
        "from django.core.asgi import get_asgi_application\n\n"
        f"os.environ.setdefault(\"DJANGO_SETTINGS_MODULE\", \"{package}.settings\")\n"
        "application = get_asgi_application()\n",
        encoding="utf-8",
    )
    manifest = project / "pyproject.toml"
    contents = manifest.read_text(encoding="utf-8").replace(
        "@PROJETO@", name.lower().replace("_", "-")
    )
    manifest.write_text(contents, encoding="utf-8")
