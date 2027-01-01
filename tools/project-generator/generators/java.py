import re
from pathlib import Path


KEYWORDS = {
    "abstract", "assert", "boolean", "break", "byte", "case", "catch", "char",
    "class", "const", "continue", "default", "do", "double", "else", "enum",
    "extends", "final", "finally", "float", "for", "goto", "if", "implements",
    "import", "instanceof", "int", "interface", "long", "native", "new",
    "package", "private", "protected", "public", "return", "short", "static",
    "strictfp", "super", "switch", "synchronized", "this", "throw", "throws",
    "transient", "try", "void", "volatile", "while",
}


def handles(model):
    return False


def postprocess(project, model, name):
    segment = name.lower().replace("-", "_")
    if segment in KEYWORDS:
        segment = "app_" + segment
    package = f"com.example.{segment}"
    package_path = Path(*package.split("."))
    for placeholder in project.rglob("__package__"):
        destination = placeholder.parent / package_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        placeholder.rename(destination)
    for path in project.rglob("*"):
        if not path.is_file() or path.suffix not in {".java", ".xml", ".kts"}:
            continue
        original = path.read_text(encoding="utf-8")
        contents = original.replace("@JAVA_PACKAGE@", package)
        contents = contents.replace("@JAVA_ARTIFACT@", name.lower().replace("_", "-"))
        contents = re.sub(
            r"(<(?:java.version|maven.compiler.release|maven.compiler.source|maven.compiler.target)>)[^<]+(</[^>]+>)",
            r"\g<1>21\g<2>",
            contents,
        )
        if contents != original:
            path.write_text(contents, encoding="utf-8")


def entry_path(entry, model, name, project):
    segment = name.lower().replace("-", "_")
    if segment in KEYWORDS:
        segment = "app_" + segment
    package_path = Path("com/example") / segment
    return entry.replace("__package__", package_path.as_posix())
