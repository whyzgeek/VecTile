"""Fail when requirements.txt drifts from the dependencies in pyproject.toml.

pyproject.toml is the source of truth; requirements.txt exists for users on
the manual `pip install -r requirements.txt` path. Run: python3 scripts/check_requirements.py
"""
import re
import sys
from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parent.parent


def normalize(req: str) -> str:
    return re.sub(r"[-_.]+", "-", req.strip().lower())


def main() -> int:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    expected = {normalize(d) for d in project["dependencies"]}
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    actual = {normalize(line) for line in lines if line.strip() and not line.lstrip().startswith("#")}
    if expected == actual:
        print("requirements.txt is in sync with pyproject.toml")
        return 0
    for dep in sorted(expected - actual):
        print(f"missing from requirements.txt: {dep}")
    for dep in sorted(actual - expected):
        print(f"not in pyproject.toml: {dep}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
