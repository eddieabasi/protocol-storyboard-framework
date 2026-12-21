from __future__ import annotations

from pathlib import Path

import pytest

from framework.pytest_plugin import assert_storyboard_passed
from framework.runner import AgentTransport, run_storyboard_file
from framework.storyboard import list_storyboards

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


@pytest.fixture
def storyboard_transport() -> AgentTransport:
    from examples.mock_agent import MockProtocolAgent

    return MockProtocolAgent()


@pytest.mark.storyboard
@pytest.mark.parametrize(
    "path",
    list_storyboards(EXAMPLES / "storyboards"),
    ids=lambda path: path.stem,
)
def test_example_storyboard_passes(path: Path, storyboard_transport: AgentTransport) -> None:
    result = run_storyboard_file(path, storyboard_transport)
    assert_storyboard_passed(result)


def test_example_suite_covers_discovery_negotiation_and_decision() -> None:
    names = {path.stem for path in list_storyboards(EXAMPLES / "storyboards")}
    assert {"discovery", "negotiation", "decision"} <= names
