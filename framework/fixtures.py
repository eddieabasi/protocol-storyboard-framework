"""Fixture loading and `{{ fixtures.* }}` / `{{ context.* }}` interpolation."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from framework.errors import FixtureError, PathLookupError
from framework.paths import resolve_path

_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_.\[\]]+)\s*\}\}")
_FULL = re.compile(r"^\{\{\s*([A-Za-z0-9_.\[\]]+)\s*\}\}$")


def load_fixture_file(path: Path) -> Any:
    if not path.is_file():
        raise FixtureError(f"Fixture file not found: {path}")
    text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()
    try:
        if suffix == ".json":
            return json.loads(text)
        if suffix in {".yaml", ".yml"}:
            return yaml.safe_load(text)
    except (json.JSONDecodeError, yaml.YAMLError) as exc:
        raise FixtureError(f"Could not parse fixture {path}: {exc}") from exc
    raise FixtureError(f"Unsupported fixture format: {path}")


def load_fixtures(mapping: dict[str, str], *, base_dir: Path) -> dict[str, Any]:
    loaded: dict[str, Any] = {}
    for name, relative in mapping.items():
        path = Path(relative)
        if not path.is_absolute():
            path = (base_dir / path).resolve()
        try:
            loaded[name] = load_fixture_file(path)
        except FixtureError as exc:
            raise FixtureError(f"Fixture '{name}' ({relative}): {exc}") from exc
    return loaded


def _lookup(reference: str, *, fixtures: dict[str, Any], context: dict[str, Any]) -> Any:
    if reference == "fixtures" or reference.startswith("fixtures."):
        root: Any = fixtures
        remainder = reference[len("fixtures") :].lstrip(".")
    elif reference == "context" or reference.startswith("context."):
        root = context
        remainder = reference[len("context") :].lstrip(".")
    else:
        raise FixtureError(f"Unknown interpolation reference: {reference}")
    if not remainder:
        return root
    try:
        return resolve_path(root, remainder)
    except PathLookupError as exc:
        raise FixtureError(f"Could not resolve {reference}") from exc


def interpolate(value: Any, *, fixtures: dict[str, Any], context: dict[str, Any]) -> Any:
    if isinstance(value, str):
        full = _FULL.match(value)
        if full:
            return _lookup(full.group(1), fixtures=fixtures, context=context)

        def replace(match: re.Match[str]) -> str:
            resolved = _lookup(match.group(1), fixtures=fixtures, context=context)
            return str(resolved)

        return _PLACEHOLDER.sub(replace, value)
    if isinstance(value, list):
        return [interpolate(item, fixtures=fixtures, context=context) for item in value]
    if isinstance(value, dict):
        return {
            key: interpolate(item, fixtures=fixtures, context=context)
            for key, item in value.items()
        }
    return value
