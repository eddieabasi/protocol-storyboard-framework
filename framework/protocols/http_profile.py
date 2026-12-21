"""HTTP decision-profile helpers."""

from __future__ import annotations

from typing import Any


def build_http_request(
    method: str,
    path: str,
    *,
    body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    request: dict[str, Any] = {
        "method": method.upper(),
        "path": path,
        "headers": headers or {},
    }
    if body is not None:
        request["body"] = body
    return request


def build_decide_request(payload: dict[str, Any]) -> dict[str, Any]:
    return build_http_request("POST", "/decide", body=payload)


def build_health_request() -> dict[str, Any]:
    return build_http_request("GET", "/health")
