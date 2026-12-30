"""Offline smoke and conformance checks. Use --python-only if Node 24.2.0+ is absent."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def check_files():
    entries = (HERE / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
    names = set()
    for entry in entries:
        digest, name = entry.split("  ", 1)
        path = (HERE / name).resolve()
        if HERE not in path.parents or name in names or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("file integrity check failed")
        names.add(name)
    expected = (HERE / "ALLOWLIST.txt").read_text(encoding="utf-8").splitlines()
    if sorted(names | {"MANIFEST.sha256"}) != expected:
        raise ValueError("file inventory mismatch")
    print(len(expected), "listed files verified", flush=True)


def main():
    if sys.argv[1:] not in ([], ["--python-only"]):
        raise SystemExit("verify.py [--python-only]")
    check_files()
    python = [sys.executable, "-I", "-B", "-X", "utf8"]
    tasks = [python + [str(HERE / f)] for f in ("test.py", "app_test.py", "tests/host_test.py", "test_tool.py")]
    if "--python-only" not in sys.argv:
        tasks += [["node", str(HERE / f)] for f in ("test.mjs", "app_test.mjs")]
        tasks += [python + [str(HERE / "demo.py"), "--cross"]]
    with TemporaryDirectory() as tmp:
        for task in tasks:
            completed = subprocess.run(task, check=True, stdout=subprocess.PIPE, cwd=tmp, timeout=120)
            output = completed.stdout.decode("utf-8").strip()
            if any(Path(arg).name == "test.mjs" for arg in task):
                if json.loads(output) != {"scenarios": 15, "pass": 349, "denials": 229}:
                    raise ValueError("Node conformance run did not finish")
            if output:
                print(output, flush=True)
    print("Offline checks passed")


if __name__ == "__main__":
    main()
