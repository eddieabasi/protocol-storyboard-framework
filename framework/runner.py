"""Execute storyboards against an agent transport and report the first divergence."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Protocol

from framework.assertions import UNSET, Assertion, evaluate_assertion, partial_match
from framework.contracts import check_protocol_contract
from framework.errors import FixtureError, StoryboardError
from framework.fixtures import interpolate, load_fixtures
from framework.storyboard import Storyboard, load_storyboard


class AgentTransport(Protocol):
    def exchange(self, protocol: str, message: dict[str, Any]) -> dict[str, Any]:
        """Send one protocol message and return the agent response."""


class CallableTransport:
    def __init__(self, handler: Any) -> None:
        self._handler = handler

    def exchange(self, protocol: str, message: dict[str, Any]) -> dict[str, Any]:
        return self._handler(protocol, message)


def as_transport(agent: Any) -> AgentTransport:
    if hasattr(agent, "exchange"):
        return agent
    if callable(agent):
        return CallableTransport(agent)
    raise StoryboardError("Agent must expose exchange(protocol, message) or be callable")


@dataclass
class StepResult:
    step_id: str
    index: int
    passed: bool
    request: dict[str, Any]
    response: Any = None
    message: str = ""


@dataclass
class StoryboardResult:
    storyboard_id: str
    passed: bool
    steps: list[StepResult] = field(default_factory=list)
    failed_step_id: str | None = None
    failure: str = ""
    total_steps: int = 0

    def report(self) -> str:
        total = self.total_steps or len(self.steps)
        if self.passed:
            return f"Storyboard '{self.storyboard_id}' passed {total} step(s)."
        failed = next((step for step in self.steps if not step.passed), None)
        header = (
            f"Storyboard '{self.storyboard_id}' failed at step "
            f"{failed.index}/{total} '{failed.step_id}'."
            if failed
            else f"Storyboard '{self.storyboard_id}' failed."
        )
        lines = [header, self.failure]
        if failed is not None:
            lines.append(f"Request: {failed.request!r}")
            lines.append(f"Response: {failed.response!r}")
        return "\n".join(line for line in lines if line)


def _base_dir(storyboard: Storyboard) -> Path:
    if storyboard.source is not None:
        return storyboard.source.parent
    return Path.cwd()


def _interpolate_assertion(
    assertion: Assertion,
    *,
    fixtures: dict[str, Any],
    context: dict[str, Any],
) -> Assertion:
    updates: dict[str, Any] = {}
    for name in (
        "equals",
        "not_equals",
        "contains",
        "min_length",
        "max_length",
        "gte",
        "lte",
        "matches",
        "one_of",
        "required_keys",
    ):
        value = getattr(assertion, name)
        if name in {"equals", "not_equals"} and value is UNSET:
            continue
        if value is None:
            continue
        updates[name] = interpolate(value, fixtures=fixtures, context=context)
    return replace(assertion, **updates) if updates else assertion


def run_storyboard(storyboard: Storyboard, agent: Any) -> StoryboardResult:
    transport = as_transport(agent)
    try:
        fixtures = load_fixtures(storyboard.fixtures, base_dir=_base_dir(storyboard))
    except FixtureError as exc:
        return StoryboardResult(
            storyboard_id=storyboard.id,
            passed=False,
            failure=str(exc),
            total_steps=len(storyboard.steps),
        )

    context = dict(storyboard.context)
    step_results: list[StepResult] = []
    total = len(storyboard.steps)

    for index, step in enumerate(storyboard.steps, start=1):
        request = interpolate(step.send, fixtures=fixtures, context=context)
        try:
            response = transport.exchange(storyboard.protocol, request)
        except Exception as exc:  # noqa: BLE001 - surface agent failures as step divergence
            result = StepResult(
                step_id=step.id,
                index=index,
                passed=False,
                request=request,
                message=f"Agent raised {type(exc).__name__}: {exc}",
            )
            step_results.append(result)
            return StoryboardResult(
                storyboard_id=storyboard.id,
                passed=False,
                steps=step_results,
                failed_step_id=step.id,
                failure=result.message,
                total_steps=total,
            )

        contract = check_protocol_contract(storyboard.protocol, request, response)
        if not contract.passed:
            result = StepResult(
                step_id=step.id,
                index=index,
                passed=False,
                request=request,
                response=response,
                message=contract.message,
            )
            step_results.append(result)
            return StoryboardResult(
                storyboard_id=storyboard.id,
                passed=False,
                steps=step_results,
                failed_step_id=step.id,
                failure=contract.message,
                total_steps=total,
            )

        if step.expect is not None:
            expected = interpolate(step.expect, fixtures=fixtures, context=context)
            matched = partial_match(expected, response)
            if not matched.passed:
                result = StepResult(
                    step_id=step.id,
                    index=index,
                    passed=False,
                    request=request,
                    response=response,
                    message=f"Expected response diverged: {matched.message}",
                )
                step_results.append(result)
                return StoryboardResult(
                    storyboard_id=storyboard.id,
                    passed=False,
                    steps=step_results,
                    failed_step_id=step.id,
                    failure=result.message,
                    total_steps=total,
                )

        for assertion in step.assertions:
            rendered = _interpolate_assertion(assertion, fixtures=fixtures, context=context)
            outcome = evaluate_assertion(response, rendered)
            if not outcome.passed:
                result = StepResult(
                    step_id=step.id,
                    index=index,
                    passed=False,
                    request=request,
                    response=response,
                    message=outcome.message,
                )
                step_results.append(result)
                return StoryboardResult(
                    storyboard_id=storyboard.id,
                    passed=False,
                    steps=step_results,
                    failed_step_id=step.id,
                    failure=outcome.message,
                    total_steps=total,
                )

        step_results.append(
            StepResult(
                step_id=step.id,
                index=index,
                passed=True,
                request=request,
                response=response,
                message="passed",
            )
        )

    return StoryboardResult(
        storyboard_id=storyboard.id,
        passed=True,
        steps=step_results,
        total_steps=total,
    )


def run_storyboard_file(path: str | Path, agent: Any) -> StoryboardResult:
    return run_storyboard(load_storyboard(path), agent)


def run_storyboard_suite(paths: list[Path], agent: Any) -> list[StoryboardResult]:
    return [run_storyboard_file(path, agent) for path in paths]
