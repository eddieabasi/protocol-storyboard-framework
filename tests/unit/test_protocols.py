from __future__ import annotations

from framework.protocols.a2a import build_message_send, data_parts
from framework.protocols.http_profile import build_http_request
from framework.protocols.mcp import build_mcp_request


def test_mcp_request_builder() -> None:
    request = build_mcp_request("tools/call", {"name": "discover_inventory"}, request_id="2")
    assert request == {
        "jsonrpc": "2.0",
        "id": "2",
        "method": "tools/call",
        "params": {"name": "discover_inventory"},
    }


def test_a2a_message_builder_and_data_parts() -> None:
    request = build_message_send(
        {"type": "offer", "cpm": 12.5, "inventory_id": "inv_news_home"},
        request_id="n1",
        message_id="m1",
    )
    assert request["method"] == "message/send"
    assert request["params"]["message"]["role"] == "user"
    response = {
        "result": {
            "parts": [
                {"kind": "text", "text": "counter"},
                {"kind": "data", "data": {"type": "counter", "cpm": 11.0}},
            ]
        }
    }
    assert data_parts(response) == [{"type": "counter", "cpm": 11.0}]


def test_http_request_builder() -> None:
    request = build_http_request("POST", "/decide", body={"campaign_id": "camp_retail"})
    assert request["method"] == "POST"
    assert request["path"] == "/decide"
    assert request["body"]["campaign_id"] == "camp_retail"
