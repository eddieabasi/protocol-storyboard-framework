"""Storyboard assertion evaluation and partial response matching."""

from __future__ import annotations

import re
from dataclasses import dataclass, fields
from typing import Any

from framework.errors import PathLookupError
from framework.paths import resolve_path

MATCHER_FIELDS = (
    "equals",
    "not_equals",
    "exists",
    "type",
    "contains",
    "min_length",
    "max_length",
    "gte",
    "lte",
    "matches",
    "one_of",
    "required_keys",
)
UNSET = object()


@dataclass(frozen=True)
class CheckResult:
    passed: bool
    message: str
    path: str = "$"


@dataclass
class Assertion:
    path: str
    equals: Any = UNSET
    not_equals: Any = UNSET
    exists: bool | None = None
    type: str | None = None
    contains: Any = None
    min_length: int | None = None
    max_length: int | None = None
    gte: float | None = None
    lte: float | None = None
    matches: str | None = None
    one_of: list[Any] | None = None
    required_keys: list[str] | None = None

    def active_matchers(self) -> dict[str, Any]:
        active: dict[str, Any] = {}
        for field in fields(self):
            if field.name == "path":
                continue
            value = getattr(self, field.name)
            if field.name in {"equals", "not_equals"}:
                if value is not UNSET:
                    active[field.name] = value
                continue
            if field.name == "contains":
                if value is not None:
                    active[field.name] = value
                continue
            if value is not None:
                active[field.name] = value
        return active


def _type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _contains(actual: Any, expected: Any) -> bool:
    if isinstance(actual, str):
        return str(expected) in actual
    if isinstance(actual, list):
        for item in actual:
            if item == expected:
                return True
            if isinstance(expected, dict) and isinstance(item, dict):
                if partial_match(expected, item).passed:
                    return True
        return False
    if isinstance(actual, dict) and isinstance(expected, dict):
        return partial_match(expected, actual).passed
    return False


def evaluate_assertion(response: Any, assertion: Assertion) -> CheckResult:
    matchers = assertion.active_matchers()
    if not matchers:
        return CheckResult(False, f"Assertion on {assertion.path} has no matchers", assertion.path)

    if assertion.exists is False:
        try:
            resolve_path(response, assertion.path)
        except PathLookupError:
            return CheckResult(True, f"{assertion.path} is absent", assertion.path)
        return CheckResult(False, f"Expected {assertion.path} to be absent", assertion.path)

    try:
        actual = resolve_path(response, assertion.path)
    except PathLookupError:
        if assertion.exists is True:
            return CheckResult(False, f"Expected path {assertion.path} to exist", assertion.path)
        return CheckResult(False, f"Path not found: {assertion.path}", assertion.path)

    if assertion.exists is True:
        return CheckResult(True, f"{assertion.path} exists", assertion.path)

    if "equals" in matchers and actual != assertion.equals:
        return CheckResult(
            False,
            f"{assertion.path}: expected {assertion.equals!r}, actual {actual!r}",
            assertion.path,
        )
    if "not_equals" in matchers and actual == assertion.not_equals:
        return CheckResult(
            False,
            f"{assertion.path}: did not expect {assertion.not_equals!r}",
            assertion.path,
        )
    if assertion.type is not None and _type_name(actual) != assertion.type:
        return CheckResult(
            False,
            f"{assertion.path}: expected type {assertion.type}, actual {_type_name(actual)}",
            assertion.path,
        )
    if assertion.contains is not None and not _contains(actual, assertion.contains):
        return CheckResult(
            False,
            f"{assertion.path}: expected to contain {assertion.contains!r}, actual {actual!r}",
            assertion.path,
        )
    if assertion.min_length is not None:
        try:
            length = len(actual)
        except TypeError:
            return CheckResult(False, f"{assertion.path}: value has no length", assertion.path)
        if length < assertion.min_length:
            return CheckResult(
                False,
                f"{assertion.path}: expected length >= {assertion.min_length}, actual {length}",
                assertion.path,
            )
    if assertion.max_length is not None:
        try:
            length = len(actual)
        except TypeError:
            return CheckResult(False, f"{assertion.path}: value has no length", assertion.path)
        if length > assertion.max_length:
            return CheckResult(
                False,
                f"{assertion.path}: expected length <= {assertion.max_length}, actual {length}",
                assertion.path,
            )
    if assertion.gte is not None:
        if not isinstance(actual, (int, float)) or isinstance(actual, bool) or actual < assertion.gte:
            return CheckResult(
                False,
                f"{assertion.path}: expected >= {assertion.gte}, actual {actual!r}",
                assertion.path,
            )
    if assertion.lte is not None:
        if not isinstance(actual, (int, float)) or isinstance(actual, bool) or actual > assertion.lte:
            return CheckResult(
                False,
                f"{assertion.path}: expected <= {assertion.lte}, actual {actual!r}",
                assertion.path,
            )
    if assertion.matches is not None:
        if not isinstance(actual, str) or re.search(assertion.matches, actual) is None:
            return CheckResult(
                False,
                f"{assertion.path}: expected to match {assertion.matches!r}, actual {actual!r}",
                assertion.path,
            )
    if assertion.one_of is not None and actual not in assertion.one_of:
        return CheckResult(
            False,
            f"{assertion.path}: expected one of {assertion.one_of!r}, actual {actual!r}",
            assertion.path,
        )
    if assertion.required_keys is not None:
        if not isinstance(actual, dict):
            return CheckResult(
                False,
                f"{assertion.path}: expected object with keys {assertion.required_keys}",
                assertion.path,
            )
        missing = [key for key in assertion.required_keys if key not in actual]
        if missing:
            return CheckResult(
                False,
                f"{assertion.path}: missing keys {missing}",
                assertion.path,
            )
    return CheckResult(True, f"{assertion.path} matched", assertion.path)


def partial_match(expected: Any, actual: Any, path: str = "$") -> CheckResult:
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return CheckResult(
                False,
                f"{path}: expected object, actual {_type_name(actual)}",
                path,
            )
        for key, value in expected.items():
            child = key if path == "$" else f"{path}.{key}"
            if key not in actual:
                return CheckResult(False, f"{child}: missing from response", child)
            nested = partial_match(value, actual[key], child)
            if not nested.passed:
                return nested
        return CheckResult(True, f"{path} matched", path)
    if isinstance(expected, list):
        if not isinstance(actual, list):
            return CheckResult(
                False,
                f"{path}: expected list, actual {_type_name(actual)}",
                path,
            )
        if len(actual) < len(expected):
            return CheckResult(
                False,
                f"{path}: expected at least {len(expected)} items, actual {len(actual)}",
                path,
            )
        for index, value in enumerate(expected):
            nested = partial_match(value, actual[index], f"{path}[{index}]")
            if not nested.passed:
                return nested
        return CheckResult(True, f"{path} matched", path)
    if expected != actual:
        return CheckResult(
            False,
            f"{path}: expected {expected!r}, actual {actual!r}",
            path,
        )
    return CheckResult(True, f"{path} matched", path)
