"""List or run storyboards from the command line."""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path
from typing import Any

from framework.runner import run_storyboard_file
from framework.storyboard import list_storyboards, load_storyboard


def load_agent(spec: str) -> Any:
    if ":" not in spec:
        raise SystemExit("Agent spec must look like package.module:ClassName")
    module_name, attribute = spec.split(":", 1)
    module = importlib.import_module(module_name)
    target = getattr(module, attribute)
    if isinstance(target, type):
        return target()
    return target


def _storyboard_paths(target: Path) -> list[Path]:
    if target.is_dir():
        return list_storyboards(target)
    return [target]


def cmd_list(target: Path) -> int:
    paths = _storyboard_paths(target)
    if not paths:
        print(f"No storyboards found in {target}")
        return 1
    for path in paths:
        storyboard = load_storyboard(path)
        print(f"{storyboard.id}\t{storyboard.protocol}\t{path}")
    return 0


def cmd_run(target: Path, agent_spec: str) -> int:
    agent = load_agent(agent_spec)
    paths = _storyboard_paths(target)
    failures = 0
    for path in paths:
        # Fresh agent instance per storyboard keeps multi-turn state isolated.
        current = load_agent(agent_spec) if isinstance(agent, object) else agent
        result = run_storyboard_file(path, current)
        status = "passed" if result.passed else "failed"
        print(f"{result.storyboard_id}: {status}")
        if not result.passed:
            failures += 1
            print(result.report())
    if failures:
        print(f"{failures} storyboard(s) failed")
        return 1
    print(f"{len(paths)} storyboard(s) passed")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="storyboard",
        description="List or run protocol compliance storyboards.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    list_parser = sub.add_parser("list", help="List storyboards in a file or directory")
    list_parser.add_argument("target")
    run_parser = sub.add_parser("run", help="Run a storyboard file or directory")
    run_parser.add_argument("target")
    run_parser.add_argument(
        "--agent",
        required=True,
        help="Agent entry point, for example examples.mock_agent:MockProtocolAgent",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    target = Path(args.target)
    if args.command == "list":
        return cmd_list(target)
    if args.command == "run":
        return cmd_run(target, args.agent)
    parser.error(f"Unknown command {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
