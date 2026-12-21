"""Dotted-path lookup used by assertions and fixture interpolation."""

from __future__ import annotations

import re
from typing import Any

from framework.errors import PathLookupError

_TOKEN = re.compile(r"([^[.\]]+)|\[(\d+)\]")


def tokenize(path: str) -> list[str | int]:
    if path in {"", "$"}:
        return []
    tokens: list[str | int] = []
    position = 0
    cleaned = path[1:] if path.startswith("$.") else path
    while position < len(cleaned):
        if cleaned[position] == ".":
            position += 1
            continue
        match = _TOKEN.match(cleaned, position)
        if match is None:
            raise PathLookupError(f"Invalid path syntax: {path}")
        name, index = match.group(1), match.group(2)
        tokens.append(int(index) if index is not None else name)
        position = match.end()
    return tokens


def resolve_path(data: Any, path: str) -> Any:
    current = data
    walked: list[str] = []
    for token in tokenize(path):
        walked.append(f"[{token}]" if isinstance(token, int) else str(token))
        label = "".join(
            part if part.startswith("[") else (("." if index else "") + part)
            for index, part in enumerate(walked)
        )
        try:
            if isinstance(token, int):
                current = current[token]
            elif isinstance(current, dict) and token in current:
                current = current[token]
            else:
                raise PathLookupError(f"Path not found: {path} (failed at {label})")
        except (IndexError, KeyError, TypeError) as exc:
            raise PathLookupError(f"Path not found: {path} (failed at {label})") from exc
    return current
