from __future__ import annotations

from pathlib import Path

from framework.cli import main

ROOT = Path(__file__).resolve().parents[2]


def test_cli_lists_example_storyboards(capsys) -> None:
    code = main(["list", str(ROOT / "examples" / "storyboards")])
    captured = capsys.readouterr()
    assert code == 0
    assert "discovery" in captured.out
    assert "negotiation" in captured.out
    assert "decision" in captured.out


def test_cli_runs_example_suite_against_mock_agent(capsys) -> None:
    code = main(
        [
            "run",
            str(ROOT / "examples" / "storyboards"),
            "--agent",
            "examples.mock_agent:MockProtocolAgent",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert "passed" in captured.out.lower()


def test_cli_returns_nonzero_when_storyboard_fails(tmp_path: Path, capsys) -> None:
    board = tmp_path / "broken.yaml"
    board.write_text(
        "id: broken\nname: Broken\nprotocol: http\nsteps:\n"
        "  - id: health\n    send: {method: GET, path: /health}\n"
        "    assertions:\n      - {path: status, equals: 200}\n",
        encoding="utf-8",
    )
    code = main(["run", str(board), "--agent", "examples.mock_agent:FailingHealthAgent"])
    captured = capsys.readouterr()
    assert code == 1
    assert "broken" in captured.out
    assert "health" in captured.out
