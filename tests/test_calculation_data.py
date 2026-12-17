"""Project entries carry independent editable inputs, including hidden values."""
import json
from pathlib import Path
import sys

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calculation_data import capture, is_calculator_key, restore, validate
from frame_models import default_model, new_beam, new_coil, new_rod, two_layer_example


def weight_case():
    return dict(cg_tube_length=121.5, cg_tube_weight=12., cg_weight_ids=[3], cg_next_weight_id=6,
                cg_weight_3_name="Elbow #3 – right", cg_weight_3_kind="Uniform weight",
                cg_weight_3_full=True, cg_weight_3_start=-32., cg_weight_3_end=154.,
                cg_weight_3_magnitude=100., cg_weight_3_position=123.25)


def load_case():
    return dict(tube_length=305.625, support_a=100.625, support_b_offset=12., tube_od=3.96875,
                tube_id=3.219, young_modulus=29e6, allowable_stress=None, tube_weight=370.,
                force_ids=[4], next_force_id=8, force_4_kind="Point load", force_4_magnitude=130.44,
                force_4_position=305.625, force_4_direction="Downward", force_4_full=False,
                force_4_start=-15., force_4_end=165.)


@pytest.mark.parametrize("kind, module, make", [
    ("coil_cg", "tube_cg_calculator.py", weight_case),
    ("tube_load", "beam_stress_calculator.py", load_case),
])
def test_restored_inputs_match_live_widgets_and_keep_hidden_values(kind, module, make):
    page = AppTest.from_file(str(ROOT / module), default_timeout=60)
    original = make()
    restore(kind, json.loads(json.dumps(original)), page.session_state)
    page.run()
    assert not page.exception
    assert len(page.metric) == 4
    assert capture(kind, page.session_state) == original
    if kind == "coil_cg":
        page.checkbox(key="cg_weight_3_full").uncheck().run()
        assert page.session_state["cg_weight_3_start"] == -32.
        assert page.session_state["cg_weight_3_end"] == 154.
        page.radio(key="cg_weight_3_kind").set_value("Point weight").run()
        assert page.session_state["cg_weight_3_position"] == 123.25
        page.button(key="cg_add_weight").click().run()
        assert page.session_state["cg_weight_ids"] == [3, 6]
    else:
        assert "6,129.07" in page.metric[1].value
        page.radio(key="force_4_kind").set_value("Uniform load").run()
        assert page.session_state["force_4_start"] == -15.
        assert page.session_state["force_4_end"] == 165.
        page.button(key="add_force").click().run()
        assert page.session_state["force_ids"] == [4, 8]
        assert page.session_state["force_8_magnitude"] is None
    assert original == make()
    assert not page.exception


@pytest.mark.parametrize("kind", ["coil_cg", "tube_load", "shipping_frame"])
def test_fresh_calculation_and_incomplete_drafts_round_trip(kind):
    data = capture(kind, {"suite_view": kind})
    if kind == "shipping_frame":
        data["beams"] = [new_beam(i, blank=True) for i in (1, 2)]
        data["coils"] = [new_coil(blank=True)]
        data["rods"] = [new_rod(blank=True)]
        data["loads"] = [dict(id="F1", name="Load 1", beam=None, kind=None,
                              x=None, end=None, value=None)]
    elif kind == "tube_load":
        data.update(load_case(), tube_od=None, force_4_magnitude=None, force_4_position=None)
    state = dict(suite_view=kind, sf_solution=object(), cg_distribution=object(),
                 force_555_remove=True, cg_weight_8_full_end=123., path="ignored")
    restore(kind, data, state)
    assert json.loads(json.dumps(capture(kind, state), allow_nan=False)) == data
    assert state["suite_view"] == kind


@pytest.mark.parametrize("path", sorted((ROOT / "tests" / "fixtures").glob("*.json")), ids=lambda p:p.stem)
def test_legacy_frame_data_does_not_share_nested_objects(path):
    model = json.loads(path.read_text())
    model["design_notes"] = {"notes": ["Keep this note"]}
    snapshot = capture("shipping_frame", {"sf_model": model})
    state = {}
    restore("shipping_frame", snapshot, state)
    assert state["sf_model"] == model
    state["sf_model"]["beams"][0]["length"] = 101
    model["design_notes"]["notes"].clear()
    assert snapshot["beams"][0]["length"] != 101
    assert snapshot["design_notes"]["notes"] == ["Keep this note"]


@pytest.mark.parametrize("bad", [
    {"suite_disclaimer_accepted": True}, {"sf_model": {}}, {"cg_weight_ids": [3, 3]},
    {"cg_weight_ids": [True]}, {"cg_next_weight_id": 3}, {"cg_tube_length": None},
    {"cg_weight_3_kind": "Point load"}, {"cg_weight_3_magnitude": -1.},
    {"cg_weight_3_full": 1}, {"cg_weight_3_name": "x" * 81}, {"cg_weight_3_name": 3},
    {"cg_weight_3_position": float("inf")}, {"cg_weight_3_start": "1/4"},
])
def test_cg_bad_imports_raise_before_mutating_state(bad):
    state = {"suite_disclaimer_accepted": False}
    with pytest.raises(ValueError):
        restore("coil_cg", weight_case() | bad, state)
    assert state == {"suite_disclaimer_accepted": False}


@pytest.mark.parametrize("bad", [
    {"force_ids": "4"}, {"tube_length": float("nan")}, {"force_4_direction": True},
    {"force_4_kind": "unknown"}, {"force_4_magnitude": -1.}, {"force_4_start": False},
    {"tube_id": -1.0}, {"young_modulus": 0.}, {"tube_od": 10**500}, {"force_8_position": 5.},
])
def test_bad_tube_fields_rejected(bad):
    with pytest.raises(ValueError):
        validate("tube_load", load_case() | bad)


def test_invalid_frames_or_unrecognized_calculator_rejected():
    frame = two_layer_example()
    frame["coils"][0]["lower"] = "B777"
    with pytest.raises(ValueError, match="unknown beam"):
        validate("shipping_frame", frame)
    frame = two_layer_example()
    frame["pins"][0]["beam"] = None
    with pytest.raises(ValueError, match="parent beam"):
        validate("shipping_frame", frame)
    frame = two_layer_example()
    frame["beams"][0]["components"] = [dict(shape="Custom draw", drawing=[])]
    with pytest.raises(ValueError, match="incompatible section"):
        validate("shipping_frame", frame)
    frame = default_model()
    frame["loading"]["factor"] = -1.
    with pytest.raises(ValueError):
        validate("shipping_frame", frame)
    for bad in ({"beams": []}, None, []):
        with pytest.raises(ValueError):
            validate("shipping_frame", bad)
    with pytest.raises(ValueError):
        restore("not-a-calculator", weight_case(), {})
    missing = weight_case()
    missing.pop("cg_weight_3_end")
    with pytest.raises(ValueError):
        validate("coil_cg", missing)


def test_session_clear_removes_calculator_fields_only():
    assert all(is_calculator_key(k) for k in [
        *weight_case(), *load_case(), "sf_model", "sf_beam_B1_x", "sf_solution", "cg_add_weight",
        "add_force", "reset_inputs", "diagram_moment", "download_csv", "calculate",
        "tube_length__text", "allowable_stress__source", "support_a__plus", "decimal_errors",
    ])
    assert not any(is_calculator_key(k) for k in ("suite_disclaimer_accepted", "suite_view", "project"))
