"""Run the full QA gate. Nothing goes into Git unless this prints GATE PASSED.

Usage (from the project root):  python tools/qa.py

Order matters: content is validated first, then Python static checks, then
unit and fuzz tests, then the page is built and checked by the JavaScript
static analysers and the browser and fuzz tests.
"""

from __future__ import annotations

import re
import shutil

# Runs a fixed list of local tool commands; no user input reaches it.
import subprocess  # nosec B404
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NPX = shutil.which("npx") or "npx"
PY = sys.executable

STEPS: list[tuple[str, list[str]]] = [
    ("Validate module content", [PY, "-m", "tools.ad_range.build", "--check"]),
    ("Python lint (ruff)", [PY, "-m", "ruff", "check", "tools", "tests"]),
    ("Python types (mypy --strict)", [PY, "-m", "mypy", "tools"]),
    ("Python security scan (bandit)", [PY, "-m", "bandit", "-q", "-r", "tools"]),
    ("Unit and fuzz tests (pytest + hypothesis)", [PY, "-m", "pytest", "-q"]),
    ("Build page", [PY, "-m", "tools.ad_range.build"]),
    ("JS security lint (eslint)", [NPX, "eslint", "-c", "qa/eslint.config.mjs", "qa/page.js"]),
    ("HTML validation", [NPX, "html-validate", "dist/index.html"]),
    ("Page and fuzz tests (jsdom + fast-check)", ["node", "qa/page.test.mjs", "dist/index.html"]),
]


def extract_script() -> None:
    """ESLint reads plain .js, so copy the page's main script out of the built HTML."""
    html = (ROOT / "dist" / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    (ROOT / "qa" / "page.js").write_text(scripts[-1], encoding="utf-8")


def main() -> int:
    for name, cmd in STEPS:
        if name.startswith("JS security"):
            extract_script()
        print(f"\n== {name}", flush=True)
        # Fixed argument list from STEPS above, never a shell string.
        result = subprocess.run(cmd, cwd=ROOT, check=False)  # noqa: S603  # nosec B603
        if result.returncode != 0:
            print(f"\nGATE FAILED at: {name}")
            return 1
    print("\nGATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
