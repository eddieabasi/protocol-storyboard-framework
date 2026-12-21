"""Framework error types."""

from __future__ import annotations


class StoryboardError(Exception):
    """Base error for storyboard loading and execution."""


class StoryboardParseError(StoryboardError):
    """Raised when a storyboard document is invalid."""


class FixtureError(StoryboardError):
    """Raised when a fixture cannot be loaded or interpolated."""


class PathLookupError(StoryboardError):
    """Raised when a dotted path cannot be resolved."""
