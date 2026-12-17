"""Regression checks against the saved-design and worksheet review cases."""
import copy
import csv
import io
import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest
import streamlit as st
from field_checks import enter, shown, numeric_fields
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from frame_calculations import section_shears
from frame_engine import solve_frame
from frame_geometry import ModelError
from frame_models import (automatic_bar_offset, base_model, incomplete_inputs,
                          load_model, model_json, new_beam, new_pin, set_section_type)
from frame_visuals import chart_csv, member_fbd


def angle():
    model = base_model()
    model['analysis'].update(elements=8, timoshenko=False)
    model['beams'] = [new_beam()]
    model['pins'] = [dict(new_pin(i), x=x) for i, x in enumerate([0., 48.], 1)]
    model['loads'] = [dict(name='Middle load', id='F1', beam='B1', kind='Point',
                           x=24., value=-1000.)]
    return model


def ui(model):
    app = AppTest.from_file(str(ROOT / 'shipping_frame_calculator.py'), default_timeout=90)
    app.session_state.sf_model = copy.deepcopy(model)
    app.run()
    assert not app.exception
    return app


@pytest.mark.parametrize('degrees,expected', [(0, -.375), (90, -3.), (180, -.375), (270, -3.)])
def test_flat_bar_uses_rotated_dimensions(degrees, expected):
    m = angle()
    b = m['beams'][0]
    set_section_type(b, 'Section + flat bar')
    main, bar = b['components']
    bar.update(rotation=degrees, dy=-.375)
    b['bar_placement'] = 'Below main shape'
    assert automatic_bar_offset(main, bar, 'Above main shape') == pytest.approx(3.)
    assert automatic_bar_offset(main, bar, 'Below main shape') == pytest.approx(expected)
    notices = []
    saved = load_model(model_json(m), notices=notices)
    assert bool(notices) == (degrees in (90, 270))
    assert saved['beams'][0]['components'][1]['dy'] == pytest.approx(expected)
    p = solve_frame(saved).beam_results['B1']['peak_stress']
    assert p['A'] == pytest.approx(3.234375)
    if degrees in (90, 270):
        assert p['stress'] == pytest.approx(5406.26155, abs=.01)
    b['bar_placement'] = 'Custom offset'
    assert load_model(model_json(m)) == m


def test_live_bar_rotation_changes_automatic_offset():
    m = angle()
    b = m['beams'][0]
    set_section_type(b, 'Section + flat bar')
    b['bar_placement'] = 'Below main shape'
    b['components'][1]['dy'] = -.375
    app = ui(m)
    app.selectbox(key='sf_beam_B1_Section + flat bar_1_rot').select(90).run()
    assert not app.exception
    assert app.session_state.sf_model['beams'][0]['components'][1]['dy'] == pytest.approx(-3.)


def test_opposed_distributed_loads_retain_their_couple_in_member_diagram():
    model = angle()
    for i, x, force in [(2, 0., -100.), (3, 36., 100.)]:
        model['loads'].append(dict(id=f'F{i}', name=f'Group {i}', kind='Uniform',
                                   beam='B1', x=x, end=x+12., value=force))
    solution = solve_frame(model)
    assert [p['force'] for p in solution.reactions] == pytest.approx([575., 425.], abs=.001)
    svg = ElementTree.fromstring(member_fbd(solution, 'B1'))
    labels = [node.text for node in svg.iter() if node.text]
    assert labels.count('Distributed resultant: 100 lbf') == 2
    assert {'6', '42'}.issubset(labels)


def test_both_shear_limits_in_worksheet_and_export():
    solution = solve_frame(angle())
    beam = solution.beam_results['B1']
    limits = section_shears(beam, beam['peak_stress'])
    assert limits == pytest.approx({'left': 500., 'right': -500.}, abs=.001)
    rows = list(csv.DictReader(io.StringIO(chart_csv(solution))))
    values = {row['side']: float(row['V']) for row in rows if float(row['x']) == 24.}
    assert values == limits
    assert any(row['side'] == 'interior' for row in rows)


def test_allowable_blanks_and_worksheet_conservation_display():
    app = ui(angle())
    enter(app,'sf_allow_beam',None)
    enter(app,'sf_allow_rod',None)
    app.button(key='sf_calculate').click().run()
    assert not app.exception and len(app.metric) == 4
    assert app.session_state.sf_model['loading']['allowable_rod'] == 0.
    app.session_state.sf_result_tab = 'Calculations'
    app.run()
    assert not app.exception
    formula = '\n'.join(q.value for q in app.latex)
    assert r'V(x_s^-)=\boxed{500' in formula
    assert r'V(x_s^+)=\boxed{-500' in formula
    text = '\n'.join(q.value for q in app.markdown)
    assert 'input 1000 lbf' in text and 'input 24000 lbf·in' in text
    assert text.count('assembled minus input') == 2
    assert 'ADMM' not in text


def test_lateral_reference_and_design_reset_do_not_reuse_attachments():
    model = angle()
    model['analysis'].update(coupled_bending=True, free_lateral=False, lateral_constraints=[
        dict(id='L1', beam='B1', x=0., kind='Displacement and rotation')])
    app = ui(model)
    app.button(key='sf_calculate').click().run()
    assert not app.exception
    assert any('end drift' in q.value for q in app.caption)
    assert not any('end-to-end chord' in q.value for q in app.caption)
    app.button(key='sf_reset_design').click().run()
    app.button(key='sf_add_beam').click().run()
    assert not app.exception
    new = app.session_state.sf_model
    assert new['beams'][0]['id'] == 'B1'
    assert new['loads'][0]['value'] == -1000.
    assert new['loads'][0]['beam'] is None
    assert new['analysis']['lateral_constraints'][0]['beam'] is None
    assert app.selectbox(key='sf_extra_F1_beam').value is None
    assert app.selectbox(key='sf_constraint_L1_beam').value is None
    assert load_model(model_json(new)) == new
    app.selectbox(key='sf_extra_F1_beam').select('B1')
    app.selectbox(key='sf_constraint_L1_beam').select('B1').run()
    assert app.session_state.sf_model['loads'][0]['beam'] == 'B1'
    assert app.session_state.sf_model['analysis']['lateral_constraints'][0]['beam'] == 'B1'


def test_incomplete_previous_preset_does_not_block_manual_section():
    app = ui(angle())
    app.selectbox(key='sf_beam_B1_type').select('HSS').run()
    assert incomplete_inputs(app.session_state.sf_model)
    app.selectbox(key='sf_beam_B1_type').select('Custom properties').run()
    assert not app.exception
    model = app.session_state.sf_model
    assert not incomplete_inputs(model)
    assert model['beams'][0]['components'] == []
    assert load_model(model_json(model)) == model
    app.button(key='sf_calculate').click().run()
    assert not app.exception and len(app.metric) == 4
    app.selectbox(key='sf_beam_B1_type').select('HSS').run()
    assert shown(app,'sf_beam_B1_HSS_0_h') is None


@pytest.mark.parametrize('group,key,value', [
    ('loading', 'factor', -1), ('loading', 'factor', .0009), ('loading', 'factor', True),
    ('loading', 'frames', 1.5), ('loading', 'frame_share', 1.2),
    ('loading', 'self_weight', 'false'), ('analysis', 'elements', 401),
    ('analysis', 'curve_resolution', 127), ('analysis', 'timoshenko', 1)])
def test_invalid_stored_settings_are_rejected(group, key, value):
    model = angle()
    model[group][key] = value
    with pytest.raises(ModelError, match=key):
        load_model(model_json(model))


def test_invalid_multiplier_upload_leaves_open_design_unchanged(monkeypatch):
    malicious = angle()
    malicious['loading']['factor'] = -1
    payload = io.BytesIO(model_json(malicious).encode())
    def uploaded_file(label, **kwargs):
        st.session_state[kwargs['key']] = payload
    monkeypatch.setattr(st, 'file_uploader', uploaded_file)
    app = ui(angle())
    before = copy.deepcopy(app.session_state.sf_model)
    app.button(key='sf_import_model').click().run()
    assert not app.exception
    assert any('loading.factor' in q.value for q in app.error)
    assert app.session_state.sf_model == before
    app.button(key='sf_calculate').click().run()
    assert app.session_state.sf_solution.checks['total_downward'] == pytest.approx(1000.)


def test_original_example_files_and_drafts_reload():
    for path in (ROOT / 'tests' / 'fixtures').glob('*.json'):
        model = load_model(path.read_text(encoding='utf-8'))
        assert load_model(model_json(model)) == model
    model = angle()
    model['loading']['factor'] = None
    assert load_model(model_json(model)) == model
    assert incomplete_inputs(model)
