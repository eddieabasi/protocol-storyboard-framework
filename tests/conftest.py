from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
STORYBOARDS = EXAMPLES / "storyboards"


@pytest.fixture
def examples_dir() -> Path:
    return EXAMPLES


@pytest.fixture
def storyboard_dir() -> Path:
    return STORYBOARDS
