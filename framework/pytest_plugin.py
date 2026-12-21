"""pytest helpers for storyboard compliance checks."""

from __future__ import annotations

from framework.runner import StoryboardResult


def pytest_configure(config: object) -> None:
    config.addinivalue_line(  # type: ignore[attr-defined]
        "markers",
        "storyboard: protocol storyboard compliance check",
    )


def assert_storyboard_passed(result: StoryboardResult) -> None:
    if not result.passed:
        raise AssertionError(result.report())
