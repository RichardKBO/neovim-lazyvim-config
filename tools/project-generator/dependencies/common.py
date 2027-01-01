import re
import subprocess
import sys


def run(command, root, timeout=300):
    subprocess.run(command, cwd=root, check=True, stdout=sys.stderr, timeout=timeout)


def package_names(item):
    if isinstance(item.get("package"), str):
        return [item["package"]]
    if isinstance(item.get("packages"), list):
        return item["packages"]
    if isinstance(item.get("crate"), str):
        return [item["crate"]]
    if isinstance(item.get("products"), list):
        return [product[2] for product in item["products"]]
    return [item["id"]]


def string_list(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str)]
    return []


def requirements_met(item, installed):
    required = string_list(item.get("requires"))
    excluded = string_list(item.get("excludes"))
    return all(name in installed for name in required) and not any(name in installed for name in excluded)


def options(model_id, entries, installed):
    results = []
    for item in entries:
        if not requirements_met(item, installed):
            continue
        names = package_names(item)
        if all(name in installed for name in names):
            continue
        results.append({
            "id": item["id"],
            "name": item["name"],
            "group": item["group"],
            "package": names,
            "dev": item.get("dev", False),
            "crate": item.get("crate"),
            "features": item.get("features", []),
            "products": item.get("products", []),
            "version": item.get("version"),
            "url": item.get("url"),
            "groupId": item.get("groupId"),
            "artifactId": item.get("artifactId"),
        })
    return results


def names_from_regex(source, expression, flags=re.MULTILINE):
    return set(re.findall(expression, source, flags))
