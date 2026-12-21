from __future__ import annotations

from framework.contracts import (
    check_a2a_exchange,
    check_http_decision,
    check_mcp_exchange,
)


def test_mcp_contract_requires_matching_id_and_result_or_error() -> None:
    request = {"jsonrpc": "2.0", "id": "1", "method": "tools/list"}
    ok = check_mcp_exchange(request, {"jsonrpc": "2.0", "id": "1", "result": {"tools": []}})
    bad_id = check_mcp_exchange(request, {"jsonrpc": "2.0", "id": "9", "result": {}})
    both = check_mcp_exchange(
        request, {"jsonrpc": "2.0", "id": "1", "result": {}, "error": {"code": -1}}
    )
    assert ok.passed is True
    assert bad_id.passed is False
    assert "id" in bad_id.message
    assert both.passed is False


def test_a2a_contract_requires_agent_message_parts() -> None:
    request = {
        "jsonrpc": "2.0",
        "id": "n1",
        "method": "message/send",
        "params": {"message": {"role": "user", "parts": [{"kind": "text", "text": "offer"}]}},
    }
    good = {
        "jsonrpc": "2.0",
        "id": "n1",
        "result": {
            "kind": "message",
            "role": "agent",
            "parts": [{"kind": "data", "data": {"type": "counter", "cpm": 11}}],
        },
    }
    bad = {"jsonrpc": "2.0", "id": "n1", "result": {"kind": "message", "role": "user", "parts": []}}
    assert check_a2a_exchange(request, good).passed is True
    assert check_a2a_exchange(request, bad).passed is False


def test_http_decision_contract_requires_known_decision_and_reason() -> None:
    ok = check_http_decision(
        {"method": "POST", "path": "/decide"},
        {"status": 200, "body": {"decision": "serve", "reason": "ELIGIBLE", "bid_cpm": 9.0}},
    )
    bad = check_http_decision(
        {"method": "POST", "path": "/decide"},
        {"status": 200, "body": {"decision": "maybe"}},
    )
    health = check_http_decision(
        {"method": "GET", "path": "/health"},
        {"status": 200, "body": {"status": "ok"}},
    )
    assert ok.passed is True
    assert bad.passed is False
    assert health.passed is True
