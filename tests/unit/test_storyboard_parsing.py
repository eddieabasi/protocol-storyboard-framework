from __future__ import annotations

import json
from pathlib import Path

import pytest

from framework.errors import StoryboardParseError
from framework.storyboard import Storyboard, load_storyboard, load_storyboard_dict


VALID = {
    "id": "mcp-discovery",
    "name": "MCP discovery",
    "protocol": "mcp",
    "description": "Two-step discovery",
    "fixtures": {"inventory": "inventory.yaml"},
    "context": {"geo": "US"},
    "steps": [
        {
            "id": "initialize",
            "send": {
                "jsonrpc": "2.0",
                "id": "1",
                "method": "initialize",
                "params": {"protocolVersion": "2025-03-26"},
            },
            "assertions": [{"path": "result.protocolVersion", "equals": "2025-03-26"}],
        },
        {
            "id": "discover",
            "send": {
                "jsonrpc": "2.0",
                "id": "2",
                "method": "tools/call",
                "params": {"name": "discover_inventory", "arguments": {"geo": "{{ context.geo }}"}},
            },
            "expect": {"jsonrpc": "2.0", "id": "2"},
            "assertions": [{"path": "result.structuredContent.matches", "min_length": 1}],
        },
    ],
}


def test_load_storyboard_dict_builds_steps_and_assertions() -> None:
    storyboard = load_storyboard_dict(VALID)
    assert isinstance(storyboard, Storyboard)
    assert storyboard.id == "mcp-discovery"
    assert storyboard.protocol == "mcp"
    assert storyboard.fixtures == {"inventory": "inventory.yaml"}
    assert storyboard.context == {"geo": "US"}
    assert [step.id for step in storyboard.steps] == ["initialize", "discover"]
    assert storyboard.steps[1].expect == {"jsonrpc": "2.0", "id": "2"}
    assert storyboard.steps[1].assertions[0].min_length == 1


def test_load_yaml_and_json_storyboards(tmp_path: Path) -> None:
    yaml_path = tmp_path / "case.yaml"
    json_path = tmp_path / "case.json"
    yaml_path.write_text(
        "id: yaml-case\nname: YAML\nprotocol: http\nsteps:\n"
        "  - id: health\n    send: {method: GET, path: /health}\n"
        "    assertions:\n      - {path: status, equals: 200}\n",
        encoding="utf-8",
    )
    json_path.write_text(json.dumps({**VALID, "id": "json-case"}), encoding="utf-8")

    yaml_board = load_storyboard(yaml_path)
    json_board = load_storyboard(json_path)
    assert yaml_board.id == "yaml-case"
    assert yaml_board.steps[0].send["path"] == "/health"
    assert json_board.id == "json-case"
    assert json_board.source == json_path


def test_rejects_unknown_protocol() -> None:
    payload = {**VALID, "protocol": "smtp"}
    with pytest.raises(StoryboardParseError, match="protocol"):
        load_storyboard_dict(payload)


def test_rejects_storyboard_without_steps() -> None:
    payload = {**VALID, "steps": []}
    with pytest.raises(StoryboardParseError, match="steps"):
        load_storyboard_dict(payload)


def test_rejects_duplicate_step_ids() -> None:
    payload = {
        **VALID,
        "steps": [
            VALID["steps"][0],
            {**VALID["steps"][0]},
        ],
    }
    with pytest.raises(StoryboardParseError, match="duplicate"):
        load_storyboard_dict(payload)


def test_rejects_step_without_expect_or_assertions() -> None:
    payload = {
        **VALID,
        "steps": [{"id": "ping", "send": {"jsonrpc": "2.0", "id": "1", "method": "ping"}}],
    }
    with pytest.raises(StoryboardParseError, match="expect or assertions"):
        load_storyboard_dict(payload)


def test_rejects_unknown_assertion_matcher() -> None:
    payload = {
        **VALID,
        "steps": [
            {
                "id": "initialize",
                "send": {"jsonrpc": "2.0", "id": "1", "method": "initialize"},
                "assertions": [{"path": "id", "approximately": "1"}],
            }
        ],
    }
    with pytest.raises(StoryboardParseError, match="approximately"):
        load_storyboard_dict(payload)
