"""Protocol contract checks applied before storyboard assertions."""

from __future__ import annotations

from typing import Any

from framework.assertions import CheckResult

HTTP_DECISIONS = ("serve", "suppress", "bid_adjust", "choose_variant", "log_only")


def check_mcp_exchange(request: dict[str, Any], response: Any) -> CheckResult:
    if not isinstance(response, dict):
        return CheckResult(False, "MCP contract: response must be an object")
    if response.get("jsonrpc") != "2.0":
        return CheckResult(False, "MCP contract: response jsonrpc must be '2.0'")
    if response.get("id") != request.get("id"):
        return CheckResult(
            False,
            f"MCP contract: response id {response.get('id')!r} does not match request id {request.get('id')!r}",
        )
    has_result = "result" in response
    has_error = "error" in response
    if has_result == has_error:
        return CheckResult(False, "MCP contract: response must contain exactly one of result or error")
    if has_error:
        error = response["error"]
        if not isinstance(error, dict) or "code" not in error or "message" not in error:
            return CheckResult(False, "MCP contract: error must include code and message")
    return CheckResult(True, "MCP contract satisfied")


def check_a2a_exchange(request: dict[str, Any], response: Any) -> CheckResult:
    if not isinstance(response, dict):
        return CheckResult(False, "A2A contract: response must be an object")
    if response.get("jsonrpc") != "2.0":
        return CheckResult(False, "A2A contract: response jsonrpc must be '2.0'")
    if response.get("id") != request.get("id"):
        return CheckResult(
            False,
            f"A2A contract: response id {response.get('id')!r} does not match request id {request.get('id')!r}",
        )
    if "error" in response and "result" not in response:
        return CheckResult(True, "A2A error response accepted")
    result = response.get("result")
    if not isinstance(result, dict):
        return CheckResult(False, "A2A contract: result must be an object")
    if result.get("kind") != "message":
        return CheckResult(False, "A2A contract: result.kind must be 'message'")
    if result.get("role") != "agent":
        return CheckResult(False, "A2A contract: result.role must be 'agent'")
    parts = result.get("parts")
    if not isinstance(parts, list) or not parts:
        return CheckResult(False, "A2A contract: result.parts must be a non-empty list")
    return CheckResult(True, "A2A contract satisfied")


def check_http_decision(request: dict[str, Any], response: Any) -> CheckResult:
    if not isinstance(response, dict):
        return CheckResult(False, "HTTP contract: response must be an object")
    if "status" not in response or not isinstance(response.get("status"), int):
        return CheckResult(False, "HTTP contract: response.status must be an integer")
    if "body" not in response:
        return CheckResult(False, "HTTP contract: response.body is required")
    path = request.get("path")
    method = str(request.get("method", "")).upper()
    if method == "POST" and path == "/decide" and response["status"] == 200:
        body = response["body"]
        if not isinstance(body, dict):
            return CheckResult(False, "HTTP contract: /decide body must be an object")
        decision = body.get("decision")
        if decision not in HTTP_DECISIONS:
            return CheckResult(
                False,
                f"HTTP contract: decision {decision!r} is not one of {list(HTTP_DECISIONS)}",
            )
        if not isinstance(body.get("reason"), str) or not body.get("reason"):
            return CheckResult(False, "HTTP contract: /decide body.reason must be a non-empty string")
    return CheckResult(True, "HTTP contract satisfied")


def check_protocol_contract(protocol: str, request: dict[str, Any], response: Any) -> CheckResult:
    if protocol == "mcp":
        return check_mcp_exchange(request, response)
    if protocol == "a2a":
        return check_a2a_exchange(request, response)
    if protocol == "http":
        return check_http_decision(request, response)
    return CheckResult(False, f"No contract checker for protocol {protocol}")
