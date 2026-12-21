from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from framework.assertions import partial_match
from framework.fixtures import interpolate
from framework.paths import resolve_path

json_scalars = st.one_of(st.none(), st.booleans(), st.integers(), st.text(max_size=12))
json_values = st.recursive(
    json_scalars,
    lambda children: st.one_of(
        st.lists(children, max_size=3),
        st.dictionaries(st.from_regex(r"[a-z]{1,6}", fullmatch=True), children, max_size=3),
    ),
    max_leaves=8,
)


@given(payload=st.dictionaries(st.from_regex(r"[a-z]{1,6}", fullmatch=True), json_scalars, min_size=1))
@settings(max_examples=40)
def test_resolve_path_returns_top_level_values(payload: dict) -> None:
    for key, value in payload.items():
        assert resolve_path(payload, key) == value


@given(payload=json_values)
@settings(max_examples=40)
def test_partial_match_is_reflexive(payload: object) -> None:
    assert partial_match(payload, payload).passed is True


@given(value=st.integers())
@settings(max_examples=30)
def test_full_placeholder_keeps_typed_fixture_values(value: int) -> None:
    rendered = interpolate(
        "{{ fixtures.campaign.max_cpm }}",
        fixtures={"campaign": {"max_cpm": value}},
        context={},
    )
    assert rendered == value
    assert isinstance(rendered, int)
