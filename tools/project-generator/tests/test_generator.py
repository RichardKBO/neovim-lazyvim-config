import importlib.util
import importlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import generate

spec = importlib.util.spec_from_file_location("project_dependencies_cli", ROOT / "dependencies.py")
project_dependencies = importlib.util.module_from_spec(spec)
spec.loader.exec_module(project_dependencies)


class ProjectGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="project generator test ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "projects with spaces"

    def test_supplemental_catalogs_merge_without_replacing_existing_models(self):
        self.assertEqual(generate.choose("java", "spring-rest")[1]["framework"], "Spring Boot")
        self.assertEqual(generate.choose("typescript", "react")[1]["scaffold"], "vite")
        self.assertEqual(generate.choose("csharp", "cli")[1]["dir"], "cli")
        self.assertEqual(generate.choose("csharp", "avalonia")[1]["template_package"], "Avalonia.Templates::12.2.1")

    def test_local_models_create_their_declared_entry_file(self):
        excluded = {"cpp", "zig"}
        generated = 0
        for language in generate.languages():
            if language["id"] in excluded:
                continue
            for model in language["models"]:
                if model.get("external_scaffold") or model.get("dotnet"):
                    continue
                if model.get("scaffold") in {"dotnet", "dart", "flutter", "vite", "next", "composer", "phoenix", "rails"}:
                    continue
                name = f"Lab{generated}"
                result = generate.generate(self.root, language, model, name)
                self.assertTrue(Path(result["entry"]).is_file(), f"{language['id']}/{model['dir']}")
                self.assertTrue(Path(result["root"]).is_relative_to(self.root.resolve()))
                generated += 1
        self.assertGreaterEqual(generated, 50)

    def test_external_scaffolds_are_blocked_before_creating_any_directory(self):
        checked = 0
        for language in generate.languages():
            for model in language["models"]:
                if not model.get("external_scaffold"):
                    continue
                with self.assertRaisesRegex(ValueError, "exige confirmação"):
                    generate.generate(self.root, language, model, f"Blocked{checked}")
                self.assertFalse((self.root / language["label"]).exists())
                checked += 1
        self.assertGreaterEqual(checked, 10)

    def test_external_scaffolds_use_pinned_tools_without_installing_project_dependencies(self):
        javascript = importlib.import_module("generators.javascript")
        _, vite = generate.choose("javascript", "react")
        project = self.root / "vite-parent" / "projeto"
        project.parent.mkdir(parents=True)

        def fake_vite(command, cwd, timeout=120):
            self.assertIn("--package=create-vite@9.4.2", command)
            self.assertIn("--no-install", command)
            project.mkdir()
            (project / "src").mkdir()
            (project / "src" / "main.jsx").write_text("export default function App() {}")
            (project / "package.json").write_text(json.dumps({
                "name": "projeto", "scripts": {"build": "vite build"},
            }))

        with patch.object(javascript, "run", side_effect=fake_vite):
            javascript.scaffold(project, vite, "ReactLab", ROOT)
        package = json.loads((project / "package.json").read_text())
        self.assertEqual(package["scripts"]["dev"], "vite --host 127.0.0.1")

        php = importlib.import_module("generators.php")
        _, symfony = generate.choose("php", "symfony-web")
        project = self.root / "symfony-parent" / "projeto"
        project.parent.mkdir(parents=True)

        def fake_composer(command, cwd, timeout=120):
            self.assertIn("--no-install", command)
            self.assertIn("symfony/skeleton", command)
            project.mkdir()
            (project / "composer.json").write_text(json.dumps({"require": {}}))

        with patch.object(php, "run", side_effect=fake_composer):
            php.scaffold(project, symfony, "SymfonyLab", ROOT)
        composer = json.loads((project / "composer.json").read_text())
        self.assertEqual(composer["require"]["symfony/twig-bundle"], "8.2.*")

    def test_flutter_scaffold_skips_dependency_installation(self):
        dart = importlib.import_module("generators.dart")
        language, model = generate.choose("dart", "flutter-web")

        def fake_flutter(command, cwd, timeout=120):
            self.assertEqual(command[:2], ["flutter", "create"])
            self.assertIn("--no-pub", command)
            self.assertIn("--platforms=web", command)
            project = Path(command[-1])
            (project / "lib").mkdir(parents=True)
            (project / "lib" / "main.dart").write_text("void main() {}")

        with patch.object(dart, "run", side_effect=fake_flutter):
            result = generate.generate(
                self.root, language, model, "FlutterWebLab",
                allow_external_scaffold=True,
            )
        self.assertTrue(Path(result["entry"]).is_file())

    def test_python_and_java_framework_templates_preserve_runtime_choices(self):
        java_language, spring = generate.choose("java", "spring-rest")
        java = generate.generate(self.root, java_language, spring, "SpringLab")
        self.assertIn("<java.version>21</java.version>", (Path(java["root"]) / "pom.xml").read_text())
        self.assertIn("com/example/springlab", java["entry"])

        python_language, django = generate.choose("python", "django")
        result = generate.generate(self.root, python_language, django, "DjangoLab")
        settings = Path(result["root"]) / "djangolab" / "settings.py"
        self.assertTrue(settings.is_file())
        self.assertTrue((Path(result["root"]) / "manage.py").is_file())

    def test_every_dependency_adapter_requires_explicit_confirmation(self):
        projects = {
            "csharp": "api",
            "dart": "shelf",
            "elixir": "phoenix",
            "go": "gin",
            "java": "spring-rest",
            "javascript": "express",
            "kotlin": "ktor",
            "php": "laravel",
            "python": "fastapi",
            "ruby": "rails",
            "rust": "axum",
            "swift": "vapor",
            "typescript": "fastify",
        }
        for language, model in projects.items():
            with self.subTest(language=language):
                with self.assertRaisesRegex(ValueError, "confirme explicitamente"):
                    project_dependencies.add(self.root, language, model, "sample", False)

    def test_dependency_list_filters_by_framework_and_existing_packages(self):
        self.root.mkdir(parents=True)
        (self.root / "package.json").write_text(json.dumps({
            "name": "fixture",
            "dependencies": {"react": "^19.0.0", "react-dom": "^19.0.0"},
        }))
        available = project_dependencies.available(self.root, "javascript", "react")
        ids = {item["id"] for item in available}
        self.assertIn("react-query", ids)
        self.assertNotIn("vue-router", ids)

    def test_dependency_catalogs_read_each_supported_manifest(self):
        targets = {
            "csharp": "api",
            "elixir": "plug",
            "go": "gin",
            "java": "spring-rest",
            "javascript": "express",
            "kotlin": "ktor",
            "php": "slim",
            "python": "fastapi",
            "ruby": "sinatra",
            "rust": "axum",
            "swift": "vapor",
            "typescript": "fastify",
        }
        for index, (language_id, model_id) in enumerate(targets.items()):
            with self.subTest(language=language_id):
                language, model = generate.choose(language_id, model_id)
                project = generate.generate(self.root, language, model, f"Deps{index}")["root"]
                items = project_dependencies.available(Path(project), language_id, model_id)
                self.assertTrue(all(item["manager"] and item["package"] for item in items))

        dart = self.root / "Dart" / "DartDeps"
        dart.mkdir(parents=True)
        (dart / "pubspec.yaml").write_text(
            "name: dart_deps\nenvironment:\n  sdk: '>=3.0.0 <4.0.0'\ndependencies:\n  shelf: ^1.0.0\n"
        )
        self.assertTrue(project_dependencies.available(dart, "dart", "shelf"))

    def test_confirmed_dependency_selection_uses_the_native_manager(self):
        self.root.mkdir(parents=True)
        (self.root / "package.json").write_text(json.dumps({
            "name": "fixture",
            "dependencies": {"express": "^5.0.0"},
        }))
        items = project_dependencies.available(self.root, "javascript", "express")
        selected = next(item for item in items if item["id"] == "helmet")
        with patch("dependencies.javascript.run") as manager:
            project_dependencies.add(self.root, "javascript", "express", selected["id"], True)
        manager.assert_called_once_with(
            ["npm", "install", "--save-prod", "--no-fund", "--no-audit", "helmet"],
            self.root,
        )

    def test_failed_manager_reports_partial_manifest_changes(self):
        self.root.mkdir(parents=True)
        (self.root / "package.json").write_text(json.dumps({
            "name": "fixture",
            "dependencies": {"express": "^5.0.0"},
        }))

        class FailingAdapter:
            MANAGER = "npm install"

            @staticmethod
            def installed(root):
                return {"express"}

            @staticmethod
            def options(model, entries, present):
                from dependencies.common import options
                return options(model, entries, present)

            @staticmethod
            def add(root, model, items):
                (root / "package-lock.json").write_text("{}")
                raise subprocess.CalledProcessError(1, ["npm", "install"])

        with patch.object(project_dependencies, "adapter_for", return_value=FailingAdapter):
            items = project_dependencies.available(self.root, "javascript", "express")
            self.assertTrue(items)
            with self.assertRaisesRegex(RuntimeError, "package-lock.json"):
                project_dependencies.add(
                    self.root, "javascript", "express", items[0]["id"], True
                )


if __name__ == "__main__":
    unittest.main()
