from urllib.request import urlopen
import re
import subprocess
import xml.etree.ElementTree as ET

from dependencies.common import options as filter_options, run


MANAGER = "Gradle"
KTOR = re.compile(r'io\.ktor:ktor-(?:server|client)-[^:"\s]+:([\d][\w.\-]*)')
SPRING = re.compile(r'id\("org\.springframework\.boot"\)\s+version\s+"([\w.\-]+)"')


def installed(root):
    manifest = root / "build.gradle.kts"
    if not manifest.is_file():
        raise ValueError("Não encontrei build.gradle.kts no projeto Kotlin.")
    return set(re.findall(r'"([A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+)(?::[^"]+)?\"', manifest.read_text(encoding="utf-8")))


def options(model, entries, present):
    if "spring" in model:
        return [
            item for item in filter_options(model, entries, present)
            if all(not package.startswith("io.ktor:") for package in item["package"])
        ]
    return [
        item for item in filter_options(model, entries, present)
        if all(not package.startswith("org.springframework.boot:") for package in item["package"])
    ]


def maven_version(group, artifact):
    path = group.replace(".", "/")
    url = f"https://repo.maven.apache.org/maven2/{path}/{artifact}/maven-metadata.xml"
    with urlopen(url, timeout=12) as response:
        version = ET.fromstring(response.read()).findtext("versioning/release")
    if not version or not re.fullmatch(r"[A-Za-z0-9.\-]+", version):
        raise ValueError(f"Não encontrei versão estável para {group}:{artifact}.")
    return version


def add(root, model, items):
    manifest = root / "build.gradle.kts"
    original = manifest.read_text(encoding="utf-8")
    ktor = KTOR.search(original)
    spring = SPRING.search(original)
    declarations = []
    for item in items:
        for coordinate in item["package"]:
            group, artifact, *version = coordinate.split(":")
            if version:
                declaration = f'{group}:{artifact}:{version[0]}'
            elif group == "io.ktor" and ktor:
                declaration = f'{group}:{artifact}:{ktor[1]}'
            elif spring:
                declaration = f'{group}:{artifact}'
            else:
                declaration = f'{group}:{artifact}:{maven_version(group, artifact)}'
            declarations.append(f'    {"testImplementation" if item["dev"] else "implementation"}("{declaration}")')
    block = re.search(r"(?ms)^dependencies\s*\{.*?^\}", original)
    if block:
        updated = original[:block.end() - 1] + "\n" + "\n".join(declarations) + "\n}" + original[block.end():]
    else:
        updated = original.rstrip() + "\n\ndependencies {\n" + "\n".join(declarations) + "\n}\n"
    if manifest.read_text(encoding="utf-8") != original:
        raise ValueError("build.gradle.kts mudou durante a seleção.")
    manifest.write_text(updated, encoding="utf-8")
    wrapper = root / "gradlew"
    command = [str(wrapper), "--no-daemon", "build"] if wrapper.is_file() else ["gradle", "--no-daemon", "build"]
    try:
        run(command, root)
    except (OSError, subprocess.SubprocessError):
        if manifest.read_text(encoding="utf-8") == updated:
            manifest.write_text(original, encoding="utf-8")
        raise
