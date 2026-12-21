"""Example of adopting the framework in a consuming project's pytest suite.

Run with:
    uv run pytest examples/test_with_pytest.py
"""

from __future__ import annotations

from pathlib import Path

import pytest

from examples.mock_agent import MockProtocolAgent
from framework.pytest_plugin import assert_storyboard_passed
from framework.runner import run_storyboard_file

STORYBOARDS = Path(__file__).resolve().parent / "storyboards"


@pytest.fixture
def agent() -> MockProtocolAgent:
    return MockProtocolAgent()


@pytest.mark.storyboard
def test_discovery_storyboard(agent: MockProtocolAgent) -> None:
    result = run_storyboard_file(STORYBOARDS / "discovery.yaml", agent)
    assert_storyboard_passed(result)
