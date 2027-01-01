import re
import subprocess
import xml.etree.ElementTree as ET

from dependencies.common import options as filter_options, run


MANAGER = "Maven dependency:resolve"
COORDINATE = re.compile(r"^[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+$")


def installed(root):
    manifest = root / "pom.xml"
    if not manifest.is_file():
        raise ValueError("Não encontrei pom.xml no projeto Java.")
    document = ET.parse(manifest)
    return {
        f"{group.text}:{artifact.text}"
        for dependency in document.iter()
        if dependency.tag.rsplit("}", 1)[-1] == "dependency"
        for group, artifact in [
            (dependency.find("{*}groupId"), dependency.find("{*}artifactId"))
        ]
        if group is not None and group.text and artifact is not None and artifact.text
    }


def options(model, entries, present):
    return filter_options(model, entries, present)


def add(root, model, items):
    manifest = root / "pom.xml"
    original = manifest.read_text(encoding="utf-8")
    dependencies = []
    for item in items:
        coordinate = item["package"][0]
        if not COORDINATE.fullmatch(coordinate):
            raise ValueError(f"Coordenada Maven inválida: {coordinate}")
        group, artifact = coordinate.split(":")
        dependencies.append(
            "    <dependency>\n"
            f"      <groupId>{group}</groupId>\n"
            f"      <artifactId>{artifact}</artifactId>\n"
            + ('      <scope>test</scope>\n' if item["dev"] else "")
            + "    </dependency>"
        )
    block = re.search(r"(?s)<dependencies>(.*?)</dependencies>", original)
    if block:
        updated = original[:block.end() - len("</dependencies>")] + "\n" + "\n".join(dependencies) + "\n  </dependencies>" + original[block.end():]
    else:
        updated = original.replace("</project>", "  <dependencies>\n" + "\n".join(dependencies) + "\n  </dependencies>\n</project>")
    if manifest.read_text(encoding="utf-8") != original:
        raise ValueError("pom.xml mudou durante a seleção.")
    manifest.write_text(updated, encoding="utf-8")
    try:
        run(["mvn", "--batch-mode", "dependency:resolve"], root)
    except (OSError, subprocess.SubprocessError):
        if manifest.read_text(encoding="utf-8") == updated:
            manifest.write_text(original, encoding="utf-8")
        raise
