from __future__ import annotations

from pathlib import Path

from framework.runner import CallableTransport, run_storyboard
from framework.storyboard import load_storyboard_dict


def _board(**overrides: object) -> dict:
    payload = {
        "id": "two-turn",
        "name": "Two turn",
        "protocol": "mcp",
        "steps": [
            {
                "id": "one",
                "send": {"jsonrpc": "2.0", "id": "1", "method": "initialize"},
                "assertions": [{"path": "result.ready", "equals": True}],
            },
            {
                "id": "two",
                "send": {"jsonrpc": "2.0", "id": "2", "method": "tools/list"},
                "expect": {"id": "2"},
                "assertions": [{"path": "result.tools", "min_length": 1}],
            },
        ],
    }
    payload.update(overrides)
    return payload


def test_runner_executes_multi_turn_storyboard_in_order() -> None:
    seen: list[str] = []

    def handler(protocol: str, message: dict) -> dict:
        seen.append(message["method"])
        if message["method"] == "initialize":
            return {"jsonrpc": "2.0", "id": message["id"], "result": {"ready": True}}
        return {
            "jsonrpc": "2.0",
            "id": message["id"],
            "result": {"tools": [{"name": "discover_inventory"}]},
        }

    result = run_storyboard(load_storyboard_dict(_board()), CallableTransport(handler))
    assert result.passed is True
    assert seen == ["initialize", "tools/list"]
    assert [step.step_id for step in result.steps] == ["one", "two"]


def test_runner_stops_at_first_diverging_step_with_clear_report() -> None:
    def handler(protocol: str, message: dict) -> dict:
        if message["method"] == "initialize":
            return {"jsonrpc": "2.0", "id": message["id"], "result": {"ready": False}}
        raise AssertionError("runner should stop after the first failed step")

    result = run_storyboard(load_storyboard_dict(_board()), CallableTransport(handler))
    assert result.passed is False
    assert result.failed_step_id == "one"
    report = result.report()
    assert "two-turn" in report
    assert "step 1/2" in report
    assert "one" in report
    assert "result.ready" in report
    assert "true" in report.lower()
    assert "false" in report.lower()


def test_runner_loads_fixtures_relative_to_storyboard(tmp_path: Path) -> None:
    fixture = tmp_path / "campaigns.yaml"
    fixture.write_text("retail:\n  max_cpm: 12\n", encoding="utf-8")
    board = load_storyboard_dict(
        {
            "id": "fixture-board",
            "name": "Fixture board",
            "protocol": "http",
            "fixtures": {"campaigns": "campaigns.yaml"},
            "steps": [
                {
                    "id": "decide",
                    "send": {
                        "method": "POST",
                        "path": "/decide",
                        "body": {"max_cpm": "{{ fixtures.campaigns.retail.max_cpm }}"},
                    },
                    "assertions": [{"path": "body.seen", "equals": 12}],
                }
            ],
        },
        source=tmp_path / "case.yaml",
    )

    def handler(protocol: str, message: dict) -> dict:
        return {"status": 200, "body": {"seen": message["body"]["max_cpm"], "decision": "serve", "reason": "ELIGIBLE"}}

    result = run_storyboard(board, CallableTransport(handler))
    assert result.passed is True
