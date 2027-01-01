import re
import subprocess
import sys


def run(command, cwd, timeout=120):
    subprocess.run(command, cwd=cwd, check=True, stdout=sys.stderr, timeout=timeout)


def identifier(name):
    return re.sub(r"[-_]+", "_", name.lower()).rstrip("_")
