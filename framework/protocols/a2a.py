"""A2A-style message helpers."""

from __future__ import annotations

from typing import Any


def build_message_send(
    data: dict[str, Any],
    *,
    request_id: str | int,
    message_id: str,
    text: str | None = None,
) -> dict[str, Any]:
    parts: list[dict[str, Any]] = []
    if text:
        parts.append({"kind": "text", "text": text})
    parts.append({"kind": "data", "data": data})
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "message/send",
        "params": {
            "message": {
                "role": "user",
                "messageId": message_id,
                "parts": parts,
            }
        },
    }


def data_parts(response: dict[str, Any]) -> list[dict[str, Any]]:
    result = response.get("result") or {}
    parts = result.get("parts") or []
    extracted: list[dict[str, Any]] = []
    for part in parts:
        if isinstance(part, dict) and part.get("kind") == "data" and isinstance(part.get("data"), dict):
            extracted.append(part["data"])
    return extracted


def first_data(response: dict[str, Any]) -> dict[str, Any] | None:
    parts = data_parts(response)
    return parts[0] if parts else None
