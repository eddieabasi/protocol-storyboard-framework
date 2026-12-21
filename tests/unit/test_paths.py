from __future__ import annotations

import pytest

from framework.errors import PathLookupError
from framework.paths import resolve_path


def test_resolve_dotted_and_indexed_paths() -> None:
    payload = {
        "result": {
            "tools": [{"name": "discover_inventory"}, {"name": "list_campaigns"}],
            "serverInfo": {"name": "mock-protocol-agent"},
        }
    }
    assert resolve_path(payload, "result.serverInfo.name") == "mock-protocol-agent"
    assert resolve_path(payload, "result.tools[1].name") == "list_campaigns"
    assert resolve_path(payload, "$") is payload


def test_missing_path_raises() -> None:
    with pytest.raises(PathLookupError, match="result.missing"):
        resolve_path({"result": {}}, "result.missing")
