"""Unit, property and fuzz tests for the content validator and page build."""

from __future__ import annotations

import contextlib
import copy
import json
from pathlib import Path
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from tools.ad_range.build import BuildError, load_content, render, to_script_json
from tools.ad_range.guides import Guide
from tools.ad_range.models import Module, TierFile

ROOT = Path(__file__).resolve().parents[1]

GOOD: dict[str, Any] = {
    "id": "E01",
    "title": "Example module",
    "attack": "T1059.001, T1027",
    "host": "Windows workstation",
    "learn": ["First idea", "Second idea"],
    "red_objective": "Run the Atomic test for T1059.001.",
    "telemetry": "Sysmon 1",
    "udm_fields": ['metadata.event_type = "PROCESS_LAUNCH"', "target.process.command_line"],
    "hunt": ["Question one?", "Question two?", "Question three?"],
    "write_up": "Write it up.",
}


def mod(**changes: Any) -> dict[str, Any]:
    m = copy.deepcopy(GOOD)
    m.update(changes)
    return m


# ---- the real content -------------------------------------------------------


def test_shipped_content_is_valid() -> None:
    data = load_content()
    ids = [m["id"] for m in data["modules"]]
    assert len(ids) == len(set(ids)), "module ids must be unique across tiers"
    assert len(ids) >= 20


def test_planned_total_in_expected_range() -> None:
    # ~100 core modules, the depth layer (capstones, variation/noise,
    # purple-team, detection-engineering, intel-report), and the H2-2026
    # current-threats expansion weighted toward incident response.
    data = load_content()
    assert 95 <= sum(t["planned"] for t in data["tiers"]) <= 180


# ---- validator rules ----------------------------------------------------------


def test_good_module_passes() -> None:
    Module.model_validate(GOOD)


@pytest.mark.parametrize(
    ("changes", "why"),
    [
        ({"id": "X01"}, "bad tier letter"),
        ({"id": "E1"}, "id too short"),
        ({"attack": "T105.001"}, "malformed technique id"),
        ({"attack": "T1059.01"}, "malformed sub-technique"),
        ({"udm_fields": ["target.proces.command_line"]}, "typo in field path"),
        ({"udm_fields": ['metadata.event_type = "PROCESS_LAUNCHED"']}, "unknown event type"),
        ({"udm_fields": []}, "no fields and no note"),
        ({"title": "<img src=x onerror=alert(1)>"}, "markup in text"),
        ({"hunt": ["only one?"]}, "too few hunt questions"),
        ({"red_objective": "x" * 281}, "red objective too long"),
        ({"surprise": "field"}, "unknown key"),
        ({"title": "tab\there"}, "control character"),
    ],
)
def test_bad_module_rejected(changes: dict[str, Any], why: str) -> None:
    with pytest.raises(ValidationError):
        Module.model_validate(mod(**changes))


def test_note_allows_empty_fields() -> None:
    Module.model_validate(mod(udm_fields=[], udm_note="Planning module"))


def test_duplicate_ids_rejected() -> None:
    with pytest.raises(ValidationError):
        TierFile.model_validate({"tier": "E", "modules": [GOOD, GOOD]})


def test_wrong_tier_letter_rejected() -> None:
    with pytest.raises(ValidationError):
        TierFile.model_validate({"tier": "A", "modules": [GOOD]})


# ---- build output safety -------------------------------------------------------


def test_script_json_cannot_close_script_tag() -> None:
    out = to_script_json({"x": "</script><script>alert(1)</script> & more"})
    assert "<" not in out and ">" not in out and "&" not in out
    assert json.loads(out)["x"].startswith("</script>")


def test_render_needs_exactly_one_placeholder() -> None:
    with pytest.raises(BuildError):
        render({}, "no placeholder here")
    with pytest.raises(BuildError):
        render({}, "__RANGE_DATA__ __RANGE_DATA__")


def test_broken_json_file_fails_cleanly(tmp_path: Path) -> None:
    (tmp_path / "tiers.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(BuildError, match="not valid UTF-8 JSON"):
        load_content(tmp_path)


def test_oversized_file_refused(tmp_path: Path) -> None:
    (tmp_path / "tiers.json").write_text(" " * 1_000_001, encoding="utf-8")
    with pytest.raises(BuildError, match="limit"):
        load_content(tmp_path)


# ---- fuzz: the validator must reject or accept, never crash ----------------------

json_values = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats(allow_nan=True) | st.text(),
    lambda kids: st.lists(kids, max_size=5) | st.dictionaries(st.text(max_size=12), kids, max_size=6),
    max_leaves=25,
)


@settings(max_examples=400, suppress_health_check=[HealthCheck.too_slow])
@given(st.dictionaries(st.sampled_from([*GOOD.keys(), "udm_note", "junk"]), json_values))
def test_fuzz_module_never_crashes(raw: dict[str, Any]) -> None:
    # Rejection is the expected, safe outcome; any other exception fails the test.
    with contextlib.suppress(ValidationError):
        Module.model_validate(raw)


@settings(max_examples=300)
@given(st.text(max_size=300))
def test_fuzz_text_fields(text: str) -> None:
    try:
        m = Module.model_validate(mod(title=text))
    except ValidationError:
        return
    assert "<" not in m.title and ">" not in m.title


@settings(max_examples=200)
@given(st.dictionaries(st.text(max_size=10), json_values, max_size=5))
def test_fuzz_script_json_roundtrip(data: dict[str, Any]) -> None:
    out = to_script_json(data)
    assert "<" not in out
    assert json.loads(out) == json.loads(json.dumps(data))


# ---- full guides ------------------------------------------------------------------

GOOD_GUIDE: dict[str, Any] = {
    "module": "F01",
    "minutes": 75,
    "objective": "Learn the thing.",
    "sections": [
        {"heading": "Briefing", "paragraphs": ["Read this."]},
        {
            "heading": "Hunt",
            "queries": [
                {
                    "label": "Search",
                    "query": 'principal.hostname = "x" nocase',
                    "explain": [{"part": "nocase", "meaning": "Ignore case."}],
                }
            ],
        },
    ],
    "answer_key": [{"question": "Q?", "answer": "A."}] * 3,
}


def test_shipped_guides_attach_to_modules() -> None:
    data = load_content()
    guided = [m for m in data["modules"] if "guide" in m]
    assert any(m["id"] == "F01" for m in guided)


def test_good_guide_passes() -> None:
    Guide.model_validate(GOOD_GUIDE)


@pytest.mark.parametrize(
    ("changes", "why"),
    [
        ({"minutes": 20}, "too short for a 1 to 1.5 hour module"),
        ({"minutes": 300}, "too long"),
        ({"module": "F1"}, "bad module id"),
        ({"objective": "<b>bold</b>"}, "markup"),
        ({"sections": [{"heading": "Empty"}]}, "too few sections"),
        ({"sections": [{"heading": "A", "paragraphs": ["x y"]}, {"heading": "Empty"}]}, "empty section"),
        ({"answer_key": []}, "no answer key"),
        ({"extra": 1}, "unknown key"),
    ],
)
def test_bad_guide_rejected(changes: dict[str, Any], why: str) -> None:
    g = copy.deepcopy(GOOD_GUIDE)
    g.update(changes)
    with pytest.raises(ValidationError):
        Guide.model_validate(g)


def _tree_with_guide(tmp_path: Path, guide: dict[str, Any], name: str = "F01.json") -> Path:
    src = ROOT / "modules"
    (tmp_path / "tiers.json").write_text((src / "tiers.json").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "F.json").write_text((src / "F.json").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "guides").mkdir()
    (tmp_path / "guides" / name).write_text(json.dumps(guide), encoding="utf-8")
    return tmp_path


def test_guide_file_name_must_match(tmp_path: Path) -> None:
    with pytest.raises(BuildError, match="file name"):
        load_content(_tree_with_guide(tmp_path, GOOD_GUIDE, "F02.json"))


def test_guide_needs_existing_module(tmp_path: Path) -> None:
    with pytest.raises(BuildError, match="no module"):
        load_content(_tree_with_guide(tmp_path, {**GOOD_GUIDE, "module": "E05"}, "E05.json"))


def test_guide_answer_key_covers_hunt(tmp_path: Path) -> None:
    short = {**GOOD_GUIDE, "answer_key": [{"question": "Q?", "answer": "A."}]}
    with pytest.raises(BuildError, match="answer key"):
        load_content(_tree_with_guide(tmp_path, short))


@settings(max_examples=300, suppress_health_check=[HealthCheck.too_slow])
@given(st.dictionaries(st.sampled_from([*GOOD_GUIDE.keys(), "junk"]), json_values))
def test_fuzz_guide_never_crashes(raw: dict[str, Any]) -> None:
    with contextlib.suppress(ValidationError):
        Guide.model_validate(raw)


def test_guide_query_allows_comparisons_but_text_does_not() -> None:
    g = copy.deepcopy(GOOD_GUIDE)
    g["sections"][1]["queries"][0]["query"] = "network.sent_bytes > 1000000"
    Guide.model_validate(g)  # comparison operators are needed in searches
    g["sections"][1]["queries"][0]["query"] = "x\nnewline"
    with pytest.raises(ValidationError):
        Guide.model_validate(g)  # control characters are still refused
    g = copy.deepcopy(GOOD_GUIDE)
    g["sections"][0]["paragraphs"] = ["<b>no markup in prose</b>"]
    with pytest.raises(ValidationError):
        Guide.model_validate(g)
