from __future__ import annotations

from pathlib import Path

import pytest

from framework.errors import FixtureError
from framework.fixtures import interpolate, load_fixtures


def test_load_named_yaml_and_json_fixtures(tmp_path: Path) -> None:
    (tmp_path / "inventory.yaml").write_text(
        "items:\n  - id: inv_1\n    geo: US\n    floor_cpm: 8.5\n",
        encoding="utf-8",
    )
    (tmp_path / "campaigns.json").write_text(
        '{"retail": {"id": "camp_retail", "max_cpm": 12}}',
        encoding="utf-8",
    )
    loaded = load_fixtures(
        {"inventory": "inventory.yaml", "campaigns": "campaigns.json"},
        base_dir=tmp_path,
    )
    assert loaded["inventory"]["items"][0]["id"] == "inv_1"
    assert loaded["campaigns"]["retail"]["max_cpm"] == 12


def test_missing_fixture_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FixtureError, match="inventory"):
        load_fixtures({"inventory": "missing.yaml"}, base_dir=tmp_path)


def test_interpolate_replaces_typed_fixture_and_context_values() -> None:
    fixtures = {"campaigns": {"retail": {"max_cpm": 12, "id": "camp_retail"}}}
    context = {"geo": "US"}
    message = {
        "geo": "{{ context.geo }}",
        "max_cpm": "{{ fixtures.campaigns.retail.max_cpm }}",
        "note": "campaign {{ fixtures.campaigns.retail.id }}",
        "nested": {"keep": 1},
    }
    rendered = interpolate(message, fixtures=fixtures, context=context)
    assert rendered["geo"] == "US"
    assert rendered["max_cpm"] == 12
    assert rendered["note"] == "campaign camp_retail"
    assert rendered["nested"]["keep"] == 1
    assert message["geo"] == "{{ context.geo }}"


def test_interpolate_unknown_reference_raises() -> None:
    with pytest.raises(FixtureError, match="fixtures.missing"):
        interpolate("{{ fixtures.missing }}", fixtures={}, context={})
