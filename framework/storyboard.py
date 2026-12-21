"""Declarative storyboard loading for YAML, JSON, and dictionaries."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from framework.assertions import MATCHER_FIELDS, UNSET, Assertion
from framework.errors import StoryboardParseError

SUPPORTED_PROTOCOLS = ("mcp", "a2a", "http")
STORYBOARD_SUFFIXES = {".yaml", ".yml", ".json"}


@dataclass
class Step:
    id: str
    send: dict[str, Any]
    expect: dict[str, Any] | None = None
    assertions: list[Assertion] = field(default_factory=list)
    name: str | None = None


@dataclass
class Storyboard:
    id: str
    name: str
    protocol: str
    steps: list[Step]
    description: str = ""
    fixtures: dict[str, str] = field(default_factory=dict)
    context: dict[str, Any] = field(default_factory=dict)
    source: Path | None = None


def _require_mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise StoryboardParseError(f"{label} must be a mapping")
    return value


def _parse_assertion(raw: Any, step_id: str) -> Assertion:
    payload = _require_mapping(raw, f"assertion in step '{step_id}'")
    if "path" not in payload or not isinstance(payload["path"], str) or not payload["path"]:
        raise StoryboardParseError(f"Step '{step_id}' assertion requires a path")
    unknown = [key for key in payload if key != "path" and key not in MATCHER_FIELDS]
    if unknown:
        raise StoryboardParseError(
            f"Step '{step_id}' has unknown assertion matcher '{unknown[0]}'"
        )
    kwargs: dict[str, Any] = {"path": payload["path"]}
    for key in MATCHER_FIELDS:
        if key in payload:
            kwargs[key] = payload[key]
    assertion = Assertion(**kwargs)
    if not assertion.active_matchers() and assertion.exists is None:
        raise StoryboardParseError(f"Step '{step_id}' assertion on {payload['path']} has no matchers")
    return assertion


def _parse_step(raw: Any, index: int) -> Step:
    payload = _require_mapping(raw, f"step {index}")
    step_id = payload.get("id")
    if not isinstance(step_id, str) or not step_id:
        raise StoryboardParseError(f"Step {index} requires an id")
    send = payload.get("send")
    if not isinstance(send, dict) or not send:
        raise StoryboardParseError(f"Step '{step_id}' requires a send mapping")
    expect = payload.get("expect")
    if expect is not None and not isinstance(expect, dict):
        raise StoryboardParseError(f"Step '{step_id}' expect must be a mapping")
    raw_assertions = payload.get("assertions") or []
    if not isinstance(raw_assertions, list):
        raise StoryboardParseError(f"Step '{step_id}' assertions must be a list")
    assertions = [_parse_assertion(item, step_id) for item in raw_assertions]
    if expect is None and not assertions:
        raise StoryboardParseError(f"Step '{step_id}' needs expect or assertions")
    name = payload.get("name")
    if name is not None and not isinstance(name, str):
        raise StoryboardParseError(f"Step '{step_id}' name must be a string")
    return Step(id=step_id, send=send, expect=expect, assertions=assertions, name=name)


def load_storyboard_dict(payload: Any, source: Path | None = None) -> Storyboard:
    data = _require_mapping(payload, "storyboard")
    storyboard_id = data.get("id")
    name = data.get("name")
    protocol = data.get("protocol")
    if not isinstance(storyboard_id, str) or not storyboard_id:
        raise StoryboardParseError("Storyboard requires an id")
    if not isinstance(name, str) or not name:
        raise StoryboardParseError("Storyboard requires a name")
    if protocol not in SUPPORTED_PROTOCOLS:
        raise StoryboardParseError(
            f"Unsupported protocol {protocol!r}; expected one of {list(SUPPORTED_PROTOCOLS)}"
        )
    steps_raw = data.get("steps")
    if not isinstance(steps_raw, list) or not steps_raw:
        raise StoryboardParseError("Storyboard requires a non-empty steps list")
    steps = [_parse_step(item, index) for index, item in enumerate(steps_raw, start=1)]
    seen: set[str] = set()
    for step in steps:
        if step.id in seen:
            raise StoryboardParseError(f"duplicate step id '{step.id}'")
        seen.add(step.id)
    fixtures = data.get("fixtures") or {}
    if not isinstance(fixtures, dict) or any(
        not isinstance(key, str) or not isinstance(value, str) for key, value in fixtures.items()
    ):
        raise StoryboardParseError("fixtures must map names to file paths")
    context = data.get("context") or {}
    if not isinstance(context, dict):
        raise StoryboardParseError("context must be a mapping")
    description = data.get("description") or ""
    if not isinstance(description, str):
        raise StoryboardParseError("description must be a string")
    return Storyboard(
        id=storyboard_id,
        name=name,
        protocol=protocol,
        steps=steps,
        description=description,
        fixtures=dict(fixtures),
        context=dict(context),
        source=source,
    )


def load_storyboard(path: str | Path) -> Storyboard:
    storyboard_path = Path(path)
    if not storyboard_path.is_file():
        raise StoryboardParseError(f"Storyboard file not found: {storyboard_path}")
    text = storyboard_path.read_text(encoding="utf-8")
    suffix = storyboard_path.suffix.lower()
    try:
        if suffix == ".json":
            payload = json.loads(text)
        elif suffix in {".yaml", ".yml"}:
            payload = yaml.safe_load(text)
        else:
            raise StoryboardParseError(f"Unsupported storyboard format: {storyboard_path}")
    except (json.JSONDecodeError, yaml.YAMLError) as exc:
        raise StoryboardParseError(f"Could not parse {storyboard_path}: {exc}") from exc
    return load_storyboard_dict(payload, source=storyboard_path)


def list_storyboards(directory: str | Path) -> list[Path]:
    root = Path(directory)
    if not root.is_dir():
        raise StoryboardParseError(f"Storyboard directory not found: {root}")
    return sorted(
        path
        for path in root.iterdir()
        if path.is_file() and path.suffix.lower() in STORYBOARD_SUFFIXES
    )


# Re-export for callers that construct assertions in Python.
__all__ = [
    "Assertion",
    "SUPPORTED_PROTOCOLS",
    "Step",
    "Storyboard",
    "UNSET",
    "list_storyboards",
    "load_storyboard",
    "load_storyboard_dict",
]
