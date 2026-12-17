"""Contact-model regressions for the independent frame calculation review."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frame_engine import solve_frame, validate_model
from frame_geometry import ModelError
from frame_models import (base_model, component, new_beam, new_coil, new_pin,
                          new_rod, two_layer_example)


def rectangle(index, y=0., z=0.):
    b = new_beam(index)
    shape = dict(type='rectangle', x=0., y=0., w=1., h=3.)
    p = component('Custom draw', drawing=[shape])
    p['dz'] = z
    b.update(y=y, section_type='Custom draw', components=[p])
    return b


def frame(*beams, supported=('B1',)):
    m = base_model()
    m['beams'] = list(beams)
    m['analysis'].update(elements=24, timoshenko=False)
    m['loading']['frames'] = 1
    for bid in supported:
        for x in (0., 48.):
            pin = new_pin(len(m['pins'])+1)
            pin.update(x=x, beam=bid)
            m['pins'].append(pin)
    return m


def add_coil(m, y=4., x=24., **fields):
    c = new_coil(len(m['coils'])+1)
    c.update(x=x, y=y, r=1., **fields)
    m['coils'].append(c)
    m['loading']['coil_weight'] = 1000.


def point(bid='B1', x=24., force=-1000.):
    return dict(id='F1', name='Point load', beam=bid, kind='Point', x=x, value=force)


def manual(index, y, width=3.):
    b = new_beam(index)
    b.update(y=y, section_type='Custom properties', auto_cut=False, components=[],
             manual=dict(A=3., I=.25, ctop=.5, cbottom=.5, As=2.5, width=width))
    return b


def test_uncut_retainer_cannot_silently_drop_its_contacts():
    m = two_layer_example()
    m['beams'][1]['auto_cut'] = False
    with pytest.raises(ModelError, match='intersects uncut beam B2'):
        solve_frame(m)


def test_uncut_end_overlap_even_when_coil_centre_lies_outside_the_member():
    b = rectangle(2, y=5.)
    b.update(auto_cut=False, x=24.5, length=10.)
    m = frame(rectangle(1), b)
    add_coil(m, y=4.5)
    with pytest.raises(ModelError, match='intersects uncut beam B2'):
        validate_model(m)


@pytest.mark.parametrize('renumber', [False, True])
def test_side_by_side_bearing_cannot_be_selected_by_beam_id(renumber):
    b = rectangle(3 if renumber else 1)
    m = frame(b, rectangle(2, z=2.), supported=(b['id'], 'B2'))
    add_coil(m)
    with pytest.raises(ModelError, match='ambiguous lower bearing'):
        solve_frame(m)


def test_explicit_bearing_cannot_skip_an_intervening_member():
    m = frame(rectangle(1), rectangle(2, y=5.), supported=('B1', 'B2'))
    add_coil(m, y=9., lower='B1')
    with pytest.raises(ModelError, match='nearer face on B2'):
        solve_frame(m)


def test_stacked_coils_cannot_fall_through_each_other():
    m = frame(rectangle(1))
    add_coil(m)
    add_coil(m, y=6.)
    with pytest.raises(ModelError, match='Coil-to-coil'):
        solve_frame(m)


def test_coil_travel_is_screened_even_when_the_beam_barely_moves():
    m = frame(rectangle(1))
    add_coil(m, y=10.)
    with pytest.raises(ModelError, match='10% frame-span'):
        solve_frame(m)


def test_loaded_coil_requires_a_lower_bearing():
    m = frame(rectangle(1))
    add_coil(m, lower='None')
    with pytest.raises(ModelError, match='needs a lower bearing'):
        validate_model(m)


@pytest.mark.parametrize('width', [3., 6.])
def test_manual_width_never_creates_a_solid_contact_pad(width):
    b = new_beam(1)
    b['components'][0]['flip_z'] = True
    m = frame(b, manual(2, 3., width), supported=('B1', 'B2'))
    m['loads'] = [point('B2')]
    with pytest.raises(ModelError, match='Manual section properties'):
        solve_frame(m)


def test_unsupported_manual_contact_after_closure_is_also_rejected():
    m = frame(rectangle(1), manual(2, 3.02), supported=('B1', 'B2'))
    m['loads'] = [point('B2')]
    with pytest.raises(ModelError, match='Manual section properties'):
        solve_frame(m)


def test_separated_manual_members_still_run_without_fictitious_bearing():
    m = frame(rectangle(1), manual(2, 5.), supported=('B1', 'B2'))
    m['loads'] = [point('B2')]
    s = solve_frame(m)
    assert not any(q['kind'] == 'beam_contact' for q in s.forces)
    assert s.beam_results['B1']['peak_stress']['stress'] == pytest.approx(0., abs=1e-4)
    assert s.beam_results['B2']['peak_stress']['stress'] == pytest.approx(24000., rel=1e-6)


@pytest.mark.parametrize('x', [24., 24.01])
def test_single_tie_cannot_supply_missing_rotational_restraint(x):
    m = frame(rectangle(1), rectangle(2, y=12.), supported=('B2',))
    m['rods'] = [{**new_rod(1), 'x': 24.}]
    m['loads'] = [point(x=x)]
    with pytest.raises(ModelError, match='mechanism|small-displacement'):
        solve_frame(m)


def test_two_ties_reproduce_determinate_load_path():
    m = frame(rectangle(1), rectangle(2, y=12.), supported=('B2',))
    m['rods'] = [{**new_rod(i), 'x': x} for i, x in enumerate((0., 48.), 1)]
    m['loads'] = [point(x=12.)]
    s = solve_frame(m)
    assert [p['force'] for p in s.reactions] == pytest.approx([750., 250.], abs=.001)
    assert [r['tension'] for r in s.rods] == pytest.approx([750., 250.], abs=.001)
    assert s.beam_results['B1']['peak_moment']['M'] == pytest.approx(9000., rel=1e-6)


@pytest.mark.parametrize('raised_half', [None, 'left', 'right'])
def test_equalized_lifts_need_both_closed_flanks_to_prevent_rocking(raised_half):
    """At equal EI only the centre bears force. A one-sided gap allows rotation."""
    m = frame(rectangle(1), rectangle(2, y=3.), supported=('B1', 'B2'))
    m['loading']['equal_reactions'] = True
    m['loads'] = [point('B2')]
    upper = m['beams'][1]
    part = upper['components'][0]
    # Keep the same EI on each half, but step one half up to open a gap.
    upper['components'] = [
        {**part, 'start': x, 'length': 24., 'dy': .02 if side == raised_half else 0.}
        for x, side in [(0., 'left'), (24., 'right')]
    ]
    if raised_half is not None:
        with pytest.raises(ModelError, match='unsupported vertical mechanism'):
            solve_frame(m)
        return
    s = solve_frame(m)
    assert [p['force'] for p in s.reactions] == pytest.approx([250.] * 4)
    assert max(abs(q['gap']) for q in s.forces) < 1e-10
    bearing = [q for q in s.forces if q['force'] > 1e-7]
    assert len(bearing) == 1
    assert bearing[0]['x'] == 24.
    assert bearing[0]['force'] == pytest.approx(500., abs=.001)
    for r in s.beam_results.values():
        assert r['peak_moment']['M'] == pytest.approx(6000., rel=1e-6)
