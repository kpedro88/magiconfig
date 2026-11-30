# Generate tests/test_argparse_magiconfig.py: the upstream CPython argparse tests for the running Python version,
# modified to use magiconfig.ArgumentParser in place of argparse.ArgumentParser.
# If the CPython "test" package (needed by these tests) is not installed, as in uv-managed Python builds,
# it is extracted from the matching CPython source release into tests/cpython-{version}/ (used by conftest.py).
import importlib
import io
import os
import platform
import re
import tarfile
import tokenize
import urllib.request

version = platform.python_version()
tests_dir = os.path.dirname(os.path.abspath(__file__))

url = f"https://github.com/python/cpython/raw/v{version}/Lib/test/test_argparse.py"
source = urllib.request.urlopen(url).read().decode("utf-8")

# replace argparse.ArgumentParser only in code, not in string literals
# (some tests run scripts from strings in subprocesses, where magiconfig is not importable)
lines = source.splitlines(keepends=True)
tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
spans = [
    (first.start, last.end) for first, dot, last in zip(tokens, tokens[1:], tokens[2:])
    if (first.type, first.string, dot.string, last.type, last.string) == (tokenize.NAME, "argparse", ".", tokenize.NAME, "ArgumentParser")
]
for (row, start), (_, end) in reversed(spans):
    lines[row - 1] = lines[row - 1][:start] + "magiconfig.ArgumentParser" + lines[row - 1][end:]

with open(os.path.join(tests_dir, "test_argparse_magiconfig.py"), "w") as outfile:
    outfile.write("import magiconfig\n")
    outfile.write("".join(lines))

try:
    importlib.import_module("test.support")
except ImportError:
    target = os.path.join(tests_dir, f"cpython-{version}")
    if not os.path.isdir(os.path.join(target, "test")):
        # release directories are named without pre-release suffixes, e.g. 3.15.0 for 3.15.0a2
        release = re.match(r"\d+\.\d+\.\d+", version).group(0)
        url = f"https://www.python.org/ftp/python/{release}/Python-{version}.tgz"
        prefix = f"Python-{version}/Lib/"
        with tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(url).read()), mode="r:gz") as tar:
            for member in tar:
                if member.isfile() and member.name.startswith(prefix + "test/"):
                    path = os.path.join(target, member.name[len(prefix):])
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "wb") as outfile:
                        outfile.write(tar.extractfile(member).read())
