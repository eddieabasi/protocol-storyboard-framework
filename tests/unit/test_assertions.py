from __future__ import annotations

from framework.assertions import Assertion, evaluate_assertion, partial_match


def test_equals_and_type_assertions_pass() -> None:
    response = {"result": {"count": 2, "ok": True}}
    assert evaluate_assertion(response, Assertion(path="result.count", equals=2, type="number")).passed
    assert evaluate_assertion(response, Assertion(path="result.ok", type="boolean")).passed


def test_failed_assertion_reports_path_expected_and_actual() -> None:
    result = evaluate_assertion({"status": 500}, Assertion(path="status", equals=200))
    assert result.passed is False
    assert result.path == "status"
    assert "200" in result.message
    assert "500" in result.message


def test_contains_length_and_range_matchers() -> None:
    response = {"matches": [{"id": "a"}, {"id": "b"}], "bid": 9.5, "reason": "ELIGIBLE"}
    assert evaluate_assertion(response, Assertion(path="matches", min_length=1, contains={"id": "a"})).passed
    assert evaluate_assertion(response, Assertion(path="bid", gte=8, lte=12)).passed
    assert evaluate_assertion(response, Assertion(path="reason", one_of=["ELIGIBLE", "LOG_ONLY"])).passed
    assert evaluate_assertion(response, Assertion(path="reason", matches="^ELIG")).passed


def test_required_keys_contract_and_exists() -> None:
    response = {"decision": "serve", "reason": "ELIGIBLE"}
    assert evaluate_assertion(
        response, Assertion(path="$", required_keys=["decision", "reason"])
    ).passed
    missing = evaluate_assertion(response, Assertion(path="bid_cpm", exists=True))
    assert missing.passed is False


def test_partial_match_allows_extra_response_fields() -> None:
    outcome = partial_match(
        {"jsonrpc": "2.0", "result": {"ok": True}},
        {"jsonrpc": "2.0", "id": "1", "result": {"ok": True, "extra": 1}},
    )
    assert outcome.passed is True


def test_partial_match_reports_diverging_path() -> None:
    outcome = partial_match({"result": {"ok": True}}, {"result": {"ok": False}})
    assert outcome.passed is False
    assert "result.ok" in outcome.message
