"""Regression coverage for frame entry, duplication and portable drafts."""
from copy import deepcopy
from pathlib import Path
import sys

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from frame_geometry import ModelError
from frame_models import (SECTION_TYPES, base_model, duplicate_part, load_model,
                          model_json, new_beam, new_coil, new_rod,
                          set_section_type, two_layer_example)


def start(model):
    app = AppTest.from_file(str(ROOT / "shipping_frame_calculator.py"), default_timeout=75)
    app.session_state.sf_model = deepcopy(model)
    app.run()
    assert not app.exception
    return app


def click(app, key):
    app.button(key=key).click().run()
    assert not app.exception


@pytest.mark.parametrize("section", [s for s in SECTION_TYPES if not s.startswith("Custom")])
def test_new_components_start_at_zero_rotation(section):
    beam = new_beam(blank=True)
    set_section_type(beam, section, blank=True)
    assert all(c["rotation"] == 0 for c in beam["components"])


def test_saved_design_controls_and_existing_rotation():
    m = base_model()
    m["beams"] = [new_beam()]
    m["beams"][0]["components"][0]["rotation"] = 270
    app = start(m)
    assert app.selectbox(key="sf_beam_B1_Angle_0_rot").value == 270
    assert any(panel.label == "Saved designs" for panel in app.sidebar.expander)
    assert not any("example" in w.label.lower() for w in
                   (*app.button, *app.selectbox, *app.expander))
    assert not any("editable example" in info.value.lower() for info in app.info)
    assert app.button(key="sf_import_model").label == "Load uploaded design"
    assert any(w.label == "Save design JSON" for w in app.get("download_button"))
    assert any(w.label == "Open saved design" for w in app.get("file_uploader"))


@pytest.mark.parametrize("kind,create", [("coils", new_coil), ("rods", new_rod)])
def test_copy_has_distinct_identity_and_no_shared_data(kind, create):
    model = base_model()
    part = create(1, blank=True)
    part.update(name="End", metadata={"tags": ["original"]})
    model[kind] = [part, dict(create(3), name="END (COPY)")]
    original = deepcopy(part)
    copied = duplicate_part(model, kind, part["id"])
    assert copied["id"] == original["id"][0]+"2"
    assert copied["name"] == "End (copy 2)"
    assert copied["x"] is None
    copied["x"] = 25.
    copied["metadata"]["tags"].append("revised")
    assert part == original


def test_duplicate_coil_copies_positions_share_and_bearings_without_stale_values():
    model = two_layer_example()
    model["coils"][0].update(x=12.125, r=1.5, share=1.75, lower="B1", upper="B2")
    app = start(model)
    click(app, "sf_coil_C2_del")
    app.text_input(key="sf_coil_C1_name").set_value("Feed")
    click(app, "sf_coil_C1_duplicate")
    original, copied = app.session_state.sf_model["coils"][:2]
    assert copied == dict(original, id="C2", name="Feed (copy)")
    assert app.session_state.sf_coil_C2_panel
    assert app.session_state.sf_share_C2 == original["share"] == 1.75
    assert app.session_state.sf_coil_C2_x == 12.125
    before = deepcopy(original)
    app.text_input(key="sf_coil_C2_name").set_value("Tail")
    app.text_input(key="sf_coil_C2_x__text").set_value("16-1/4").run()
    assert app.session_state.sf_model["coils"][0] == before
    assert app.session_state.sf_model["coils"][1]["name"] == "Tail"
    assert app.session_state.sf_model["coils"][1]["x"] == 16.25


def test_duplicate_rod_keeps_manual_seats_radius_and_thread_inputs_after_reload():
    model = two_layer_example()
    model["rods"][0].update(diameter=.6875, tpi=9., manual_seats=True,
                            weld_y=1.5, nut_y=6.5, auto_length=False, free_length=5.)
    app = start(model)
    app.checkbox(key="sf_rod_T1_radius_mode").check().run()
    click(app, "sf_rod_T1_duplicate")
    original, copied = app.session_state.sf_model["rods"][:2]
    assert copied == dict(original, id="T6", name="Rod 6")
    assert app.session_state.sf_rod_T6_panel
    assert app.session_state.sf_rod_T6_radius == .34375
    reloaded = start(load_model(model_json(app.session_state.sf_model)))
    assert reloaded.session_state.sf_model["rods"][1] == copied
    assert reloaded.session_state.sf_rod_T6_radius_mode
    assert reloaded.session_state.sf_rod_T6_radius == .34375
    reloaded.checkbox(key="sf_rod_T6_radius_mode").uncheck().run()
    assert reloaded.session_state.sf_rod_T6_d == .6875
    reloaded.text_input(key="sf_rod_T6_x__text").set_value("6+1/2").run()
    assert reloaded.session_state.sf_model["rods"][1]["x"] == 6.5
    assert reloaded.session_state.sf_model["rods"][0] == original


def test_copy_cannot_reuse_a_value_hidden_by_invalid_input():
    model = base_model()
    model["coils"] = [new_coil(1)]
    app = start(model)
    app.text_input(key="sf_coil_C1_x__text").set_value("1/0")
    click(app, "sf_coil_C1_duplicate")
    assert len(app.session_state.sf_model["coils"]) == 1
    assert app.error
    app.text_input(key="sf_coil_C1_x__text").set_value("8-3/4")
    click(app, "sf_coil_C1_duplicate")
    assert [q["x"] for q in app.session_state.sf_model["coils"]] == [8.75, 8.75]


def test_custom_draft_roundtrip_preserves_pending_points_and_validates_them():
    model = base_model()
    beam = set_section_type(new_beam(1), "Custom draw")
    model["beams"] = [beam]
    part = beam["components"][0]
    part["draft"] = [[-1.,0.], [2.25,0.], [2.25,1.]]
    assert load_model(model_json(model)) == model
    part["draft"].append([2., "bad"])
    with pytest.raises(ModelError, match="coordinate pairs"):
        load_model(model_json(model))
