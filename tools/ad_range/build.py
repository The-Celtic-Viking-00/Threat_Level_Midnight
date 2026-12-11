"""Validate every module file, then bake the tracker page.

Usage (from the project root):
    python -m tools.ad_range.build            # validate and write dist/index.html
    python -m tools.ad_range.build --check    # validate only

Exit code 0 means every file passed. Any failure prints the file and the
problem and writes nothing, so a broken module can never reach the page.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .guides import Guide
from .models import TierFile, TiersFile

ROOT = Path(__file__).resolve().parents[2]
MODULES = ROOT / "modules"
TEMPLATE = ROOT / "src" / "page" / "template.html"
OUT = ROOT / "dist" / "index.html"
PLACEHOLDER = "__RANGE_DATA__"
MAX_FILE_BYTES = 1_000_000  # refuse oversized input before parsing it


class BuildError(Exception):
    """A content or template problem, with a message meant for a person."""


def _read_json(path: Path) -> Any:
    size = path.stat().st_size
    if size > MAX_FILE_BYTES:
        raise BuildError(f"{path.name}: file is {size} bytes, limit is {MAX_FILE_BYTES}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BuildError(f"{path.name}: not valid UTF-8 JSON ({exc})") from exc


def _explain(path: Path, exc: ValidationError) -> str:
    lines = [f"{path.name}: {exc.error_count()} problem(s)"]
    for err in exc.errors():
        where = ".".join(str(p) for p in err["loc"])
        lines.append(f"  - {where}: {err['msg']}")
    return "\n".join(lines)


def load_content(modules_dir: Path = MODULES) -> dict[str, Any]:
    """Return the validated content as plain JSON-ready data."""
    tiers_path = modules_dir / "tiers.json"
    try:
        tiers = TiersFile.model_validate(_read_json(tiers_path))
    except ValidationError as exc:
        raise BuildError(_explain(tiers_path, exc)) from exc

    modules: list[dict[str, Any]] = []
    for tier in tiers.tiers:
        path = modules_dir / f"{tier.id}.json"
        if not path.exists():
            continue  # tier not built yet
        try:
            tf = TierFile.model_validate(_read_json(path))
        except ValidationError as exc:
            raise BuildError(_explain(path, exc)) from exc
        if tf.tier != tier.id:
            raise BuildError(f"{path.name}: says tier {tf.tier!r}, expected {tier.id!r}")
        if len(tf.modules) > tier.planned:
            raise BuildError(f"{path.name}: {len(tf.modules)} modules but only {tier.planned} planned")
        modules.extend({**m.model_dump(exclude_none=True), "tier": tier.id} for m in tf.modules)

    _attach_guides(modules_dir / "guides", modules)
    return {"tiers": [t.model_dump() for t in tiers.tiers], "modules": modules}


def _attach_guides(guides_dir: Path, modules: list[dict[str, Any]]) -> None:
    """Validate guides/<ID>.json files and attach each to its module."""
    if not guides_dir.is_dir():
        return
    by_id = {m["id"]: m for m in modules}
    for path in sorted(guides_dir.glob("*.json")):
        try:
            guide = Guide.model_validate(_read_json(path))
        except ValidationError as exc:
            raise BuildError(_explain(path, exc)) from exc
        if path.stem != guide.module:
            raise BuildError(f"{path.name}: file name must match its module id {guide.module!r}")
        module = by_id.get(guide.module)
        if module is None:
            raise BuildError(f"{path.name}: no module {guide.module!r} exists")
        if len(guide.answer_key) < len(module["hunt"]):
            raise BuildError(f"{path.name}: answer key must cover all {len(module['hunt'])} hunt questions")
        module["guide"] = guide.model_dump(exclude_none=True)


def to_script_json(data: dict[str, Any]) -> str:
    """JSON safe to place inside <script type="application/json">.

    Escaping < > & stops any text from closing the script element early.
    """
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def render(data: dict[str, Any], template: str) -> str:
    if template.count(PLACEHOLDER) != 1:
        raise BuildError(f"template must contain {PLACEHOLDER} exactly once")
    return template.replace(PLACEHOLDER, to_script_json(data))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="validate only, write nothing")
    args = parser.parse_args(argv)
    try:
        data = load_content()
        if not args.check:
            html = render(data, TEMPLATE.read_text(encoding="utf-8"))
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_text(html, encoding="utf-8")
    except BuildError as exc:
        print(f"BUILD FAILED\n{exc}", file=sys.stderr)
        return 1
    n = len(data["modules"])
    print(f"OK: {n} modules valid" + ("" if args.check else f", wrote {OUT.relative_to(ROOT)}"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
