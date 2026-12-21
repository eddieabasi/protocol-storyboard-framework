"""MCP-style JSON-RPC helpers."""

from __future__ import annotations

from typing import Any


def build_mcp_request(
    method: str,
    params: dict[str, Any] | None = None,
    *,
    request_id: str | int,
) -> dict[str, Any]:
    message: dict[str, Any] = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        message["params"] = params
    return message


def build_initialize(
    *,
    request_id: str | int = "init",
    protocol_version: str = "2025-03-26",
    client_name: str = "protocol-storyboard-runner",
) -> dict[str, Any]:
    return build_mcp_request(
        "initialize",
        {
            "protocolVersion": protocol_version,
            "capabilities": {},
            "clientInfo": {"name": client_name, "version": "0.1.0"},
        },
        request_id=request_id,
    )


def build_tools_call(
    name: str,
    arguments: dict[str, Any] | None = None,
    *,
    request_id: str | int,
) -> dict[str, Any]:
    return build_mcp_request(
        "tools/call",
        {"name": name, "arguments": arguments or {}},
        request_id=request_id,
    )
