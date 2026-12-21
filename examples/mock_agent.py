"""Minimal mock agent that speaks MCP, A2A, and the HTTP decision profile."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load(name: str) -> Any:
    return yaml.safe_load((FIXTURES / name).read_text(encoding="utf-8"))


class MockProtocolAgent:
    """In-process agent used by the example storyboards and pytest suite."""

    def __init__(self) -> None:
        self.inventory = list(_load("inventory.yaml")["items"])
        self.campaign = dict(_load("campaigns.yaml")["retail"])
        self.offers = dict(_load("offers.yaml"))
        self._last_counter_cpm: float | None = None

    def exchange(self, protocol: str, message: dict[str, Any]) -> dict[str, Any]:
        if protocol == "mcp":
            return self._mcp(message)
        if protocol == "a2a":
            return self._a2a(message)
        if protocol == "http":
            return self._http(message)
        raise ValueError(f"Unsupported protocol: {protocol}")

    def _mcp(self, message: dict[str, Any]) -> dict[str, Any]:
        method = message.get("method")
        request_id = message.get("id")
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "mock-protocol-agent", "version": "0.1.0"},
                },
            }
        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": [
                        {
                            "name": "discover_inventory",
                            "description": "Filter and rank advertising inventory",
                        },
                        {
                            "name": "list_campaigns",
                            "description": "Return the active campaign fixture",
                        },
                    ]
                },
            }
        if method == "tools/call":
            params = message.get("params") or {}
            name = params.get("name")
            arguments = params.get("arguments") or {}
            if name == "discover_inventory":
                matches = self._discover(arguments)
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "isError": False,
                        "structuredContent": {
                            "campaign_id": self.campaign["id"],
                            "matches": matches,
                        },
                    },
                }
            if name == "list_campaigns":
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "isError": False,
                        "structuredContent": {"campaigns": [self.campaign]},
                    },
                }
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def _discover(self, arguments: dict[str, Any]) -> list[dict[str, Any]]:
        geo = arguments.get("geo", self.campaign["geo"])
        fmt = arguments.get("format", self.campaign["format"])
        max_floor = float(arguments.get("max_floor_cpm", self.campaign["max_cpm"]))
        matches = [
            item
            for item in self.inventory
            if item["geo"] == geo
            and item["format"] == fmt
            and item["brand_safety"] == "safe"
            and float(item["floor_cpm"]) <= max_floor
        ]
        matches.sort(key=lambda item: float(item["floor_cpm"]))
        return [
            {
                **item,
                "rank": index,
                "reason": "Matches campaign geo, format, brand safety, and max CPM",
            }
            for index, item in enumerate(matches, start=1)
        ]

    def _a2a(self, message: dict[str, Any]) -> dict[str, Any]:
        request_id = message.get("id")
        data = self._first_data(message)
        inventory_id = data.get("inventory_id", "inv_news_home")
        offer = self.offers[inventory_id]
        buyer_cpm = float(data.get("cpm", 0))
        max_cpm = float(self.campaign["max_cpm"])
        floor = float(offer["seller_floor_cpm"])
        action = data.get("type", "offer")

        if buyer_cpm > max_cpm:
            payload = {
                "type": "reject",
                "reason": "above_campaign_max",
                "cpm": buyer_cpm,
                "inventory_id": inventory_id,
            }
        elif buyer_cpm >= floor:
            payload = {
                "type": "accept",
                "reason": "within_floor_and_campaign_max",
                "cpm": buyer_cpm,
                "inventory_id": inventory_id,
                "action": action,
            }
        else:
            self._last_counter_cpm = floor
            payload = {
                "type": "counter",
                "reason": "below_seller_floor",
                "cpm": floor,
                "inventory_id": inventory_id,
            }
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "kind": "message",
                "role": "agent",
                "messageId": f"agent-{request_id}",
                "parts": [
                    {"kind": "text", "text": payload["type"]},
                    {"kind": "data", "data": payload},
                ],
            },
        }

    def _first_data(self, message: dict[str, Any]) -> dict[str, Any]:
        parts = ((message.get("params") or {}).get("message") or {}).get("parts") or []
        for part in parts:
            if isinstance(part, dict) and part.get("kind") == "data":
                data = part.get("data")
                if isinstance(data, dict):
                    return data
        return {}

    def _http(self, message: dict[str, Any]) -> dict[str, Any]:
        method = str(message.get("method", "")).upper()
        path = message.get("path")
        if method == "GET" and path == "/health":
            return {"status": 200, "body": {"status": "ok", "agent": "mock-protocol-agent"}}
        if method == "POST" and path == "/decide":
            body = message.get("body") or {}
            return {"status": 200, "body": self._decide(body)}
        return {"status": 404, "body": {"error": "not_found"}}

    def _decide(self, body: dict[str, Any]) -> dict[str, Any]:
        inventory_id = body.get("inventory_id")
        item = next((entry for entry in self.inventory if entry["id"] == inventory_id), None)
        if item is None:
            return {"decision": "suppress", "reason": "UNKNOWN_INVENTORY"}
        if item["brand_safety"] != "safe" or body.get("brand_safety") == "unsafe":
            return {"decision": "suppress", "reason": "BRAND_SAFETY"}
        floor = float(body.get("floor_cpm", item["floor_cpm"]))
        max_cpm = float(body.get("max_cpm", self.campaign["max_cpm"]))
        if floor > max_cpm:
            return {"decision": "suppress", "reason": "FLOOR_ABOVE_MAX"}
        bid = min(max_cpm, round(floor * 1.1, 2))
        return {
            "decision": "serve",
            "reason": "ELIGIBLE",
            "bid_cpm": bid,
            "inventory_id": inventory_id,
            "campaign_id": body.get("campaign_id", self.campaign["id"]),
        }


class FailingHealthAgent(MockProtocolAgent):
    """Used by CLI tests to show a diverging HTTP storyboard."""

    def _http(self, message: dict[str, Any]) -> dict[str, Any]:
        if str(message.get("method", "")).upper() == "GET" and message.get("path") == "/health":
            return {"status": 503, "body": {"status": "down"}}
        return super()._http(message)
