"""Load conservation, independent static solutions and mixed solver checks."""
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import frame_engine as engine
from frame_models import base_model, component, new_beam, new_pin, two_layer_example


def simple_span():
    m = base_model()
    b = new_beam()
    b['section_type'] = 'Custom draw'
    b['components'] = [component('Custom draw', drawing=[
        dict(type='rectangle', x=0., y=0., w=1., h=3.)])]
    m['beams'] = [b]
    m['pins'] = [dict(new_pin(i), x=x) for i,x in enumerate((0.,48.), 1)]
    m['loading'].update(frames=1, self_weight=False)
    m['loads'] = [
        dict(id='F1', name='Point', beam='B1', kind='Point', x=24., value=-100.),
        dict(id='F2', name='Strip', beam='B1', kind='Uniform',
             x=24.666667, end=25.333333, value=-900.)]
    return m


@pytest.mark.parametrize('n', [24,48,72,144,288])
@pytest.mark.parametrize('shear', [False,True])
def test_six_decimal_strip_never_disappears(n,shear):
    m = simple_span()
    m['analysis']['timoshenko'] = shear
    s = engine.solve_frame(m,n)
    assert s.checks['input_load_downward'] == 1000.
    assert s.checks['input_load_moment'] == 24900.
    assert abs(s.checks['load_force_error']) < 1e-9
    assert abs(s.checks['load_moment_error']) < 1e-8
    assert [p['force'] for p in s.reactions] == pytest.approx([481.25,518.75], abs=1e-7)
    # Zero of V(x) between the ends of the strip, with S = 1.5 in^3.
    a, q = 24.666667, 900./(25.333333-24.666667)
    x = a+(481.25-100.)/q
    moment = 481.25*x-100.*(x-24.)-q*(x-a)**2/2
    peak = s.beam_results['B1']['peak_stress']
    assert peak['x'] == pytest.approx(x, abs=1e-8)
    assert peak['stress'] == pytest.approx(moment/1.5, abs=1e-6)


@pytest.mark.parametrize('n', [71,72,73])
def test_angle_point_near_old_grid_line(n):
    m = simple_span()
    m['beams'] = [new_beam()]
    m['analysis'].update(coupled_bending=True, timoshenko=False)
    m['loads'] = [dict(m['loads'][0], x=24.001, value=-1000.)]
    s = engine.solve_frame(m,n)
    right = 1000*24.001/48
    assert [p['force'] for p in s.reactions] == pytest.approx([1000-right,right],abs=1e-7)
    assert s.beam_results['B1']['peak_moment']['M'] == pytest.approx((1000-right)*24.001, abs=1e-6)
    assert s.checks['stabilizer_max_force'] == 0.


def test_overlapping_signed_loads_and_factor():
    m = simple_span()
    m['loading'].update(frame_share=None, equal_frames=True, factor=1.7)
    m['loads'].append(dict(m['loads'][1], id='F3', x=25., end=27., value=80.))
    s = engine.solve_frame(m,32)
    right = (24900-80*26)*1.7/48.
    assert [p['force'] for p in s.reactions] == pytest.approx([920*1.7-right,right], abs=1e-7)


@pytest.mark.parametrize('entry', [0,1])
def test_corrupt_force_or_pure_couple_is_detected(monkeypatch,entry):
    original = engine.element_flexibility
    def damaged(*args):
        K, fe, J, H = original(*args)
        if args[-1]:
            fe[entry] += 0.1
        return K,fe,J,H
    monkeypatch.setattr(engine, 'element_flexibility', damaged)
    with pytest.raises(engine.ModelError, match='entered forces and moments'):
        engine.solve_frame(simple_span(),24)


def test_unknown_load_cannot_be_skipped():
    m = simple_span()
    m['loads'][0]['kind'] = 'Unknown'
    with pytest.raises(engine.ModelError, match='Point or Uniform'):
        engine.assemble(m)


@pytest.mark.parametrize('coupled',[False,True])
@pytest.mark.parametrize('shear',[False,True])
def test_flexibility_and_equilibrium_are_consistent(coupled,shear):
    m = simple_span()
    m['beams'] = [new_beam()]
    m['analysis'].update(coupled_bending=coupled,timoshenko=shear)
    for e in engine.assemble(m,8)['elements']:
        T,F = e.maps
        np.testing.assert_allclose(T @ np.linalg.solve(F,T.T), e.K, rtol=1e-11, atol=2e-6)


def test_predictor_fallback_still_requires_verified_equilibrium(monkeypatch):
    original = engine.solve_mixed
    def require_predictor(a, force, eps, initial=None):
        if initial is None:
            return None
        return original(a,force,eps,initial)
    monkeypatch.setattr(engine,'solve_mixed',require_predictor)
    s = engine.solve_frame(two_layer_example(),16)
    assert s.iterations[-1]['OSQP_prediction_steps'] > 0
    assert abs(s.checks['vertical_residual']) < 0.001
    assert s.iterations[-1]['compatibility_error'] < 1e-9


def test_mesh_check_compares_bearing_and_reactions():
    s = engine.solve_frame(two_layer_example(),16)
    rows = engine.mesh_check(s)
    labels = [r['quantity'] for r in rows]
    assert labels.count('Lifting reaction') == len(s.reactions)
    assert labels.count('Peak stress position x') == len(s.beam_results)
    assert labels.count('Rod tension') == len(s.rods)
    assert sum('bearing /' in label for label in labels) == sum(q['kind'].startswith('coil_') for q in s.forces)
    assert all(np.isfinite(r['absolute_change']) for r in rows)


def test_mesh_check_continuous_bearing_uses_physical_resultants():
    m = simple_span()
    m['beams'].append(dict(m['beams'][0],id='B2',name='Upper',y=3.))
    m['loads'] = [dict(m['loads'][1],beam='B2',x=0.,end=48.,value=-1000.)]
    s = engine.solve_frame(m,16)
    rows = {r['quantity']:r for r in engine.mesh_check(s) if r['beam']=='B1 / B2'}
    for key in ('current','refined'):
        assert rows['Beam bearing resultant'][key] == pytest.approx(1000.,abs=1e-6)
        assert rows['Bearing moment about x = 0'][key] == pytest.approx(24000.,abs=1e-6)


def test_refined_lateral_reactions_are_keyed_by_location_and_component():
    m = simple_span()
    m['beams'] = [new_beam()]
    m['analysis'].update(coupled_bending=True,free_lateral=False,
        lateral_constraints=[dict(id=f'L{i}',beam='B1',name='Guide',x=x,
                             kind='Displacement and rotation') for i,x in enumerate((0.,48.))])
    rows = engine.mesh_check(engine.solve_frame(m,16))
    lateral = [r for r in rows if r['quantity'].startswith('Lateral')]
    assert len(lateral) == 4
    assert {r['units'] for r in lateral} == {'lbf','lbf·in'}
    assert all(r['absolute_change']<1e-6 for r in lateral)
