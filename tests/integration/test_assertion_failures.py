from __future__ import annotations

from framework.pytest_plugin import assert_storyboard_passed
from framework.runner import CallableTransport, run_storyboard
from framework.storyboard import load_storyboard_dict


def test_contract_failure_is_reported_before_storyboard_assertions() -> None:
    board = load_storyboard_dict(
        {
            "id": "bad-mcp",
            "name": "Bad MCP",
            "protocol": "mcp",
            "steps": [
                {
                    "id": "list",
                    "send": {"jsonrpc": "2.0", "id": "1", "method": "tools/list"},
                    "assertions": [{"path": "result.tools", "type": "list"}],
                }
            ],
        }
    )

    def handler(protocol: str, message: dict) -> dict:
        return {"jsonrpc": "2.0", "id": "wrong", "result": {"tools": []}}

    result = run_storyboard(board, CallableTransport(handler))
    assert result.passed is False
    assert "contract" in result.report().lower()
    assert "id" in result.report()


def test_assert_storyboard_passed_raises_with_report() -> None:
    board = load_storyboard_dict(
        {
            "id": "health",
            "name": "Health",
            "protocol": "http",
            "steps": [
                {
                    "id": "health",
                    "send": {"method": "GET", "path": "/health"},
                    "assertions": [{"path": "status", "equals": 200}],
                }
            ],
        }
    )

    def handler(protocol: str, message: dict) -> dict:
        return {"status": 503, "body": {"status": "down"}}

    result = run_storyboard(board, CallableTransport(handler))
    try:
        assert_storyboard_passed(result)
    except AssertionError as exc:
        assert "health" in str(exc)
        assert "503" in str(exc)
    else:
        raise AssertionError("expected assertion failure")
