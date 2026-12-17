"""Independent critical-section benchmarks for the frame result search."""
import math
from pathlib import Path
import sys

import pytest
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frame_engine import solve_frame
from frame_models import base_model, new_beam, new_coil, new_pin, set_section_type


def simple_angle(length, divisions):
    m = base_model()
    m['beams'] = [dict(new_beam(), length=length)]
    m['pins'] = [dict(new_pin(1), x=0.), dict(new_pin(2), x=length)]
    m['loading'].update(frames=1, self_weight=False)
    m['analysis'].update(elements=divisions, timoshenko=False)
    return m


def cut_angle_reference(d, length, width, t, yc, radius, weight, top):
    """A vertical rectangle plus the horizontal outstand, d from midspan."""
    height = min(3., yc - math.sqrt(radius**2 - d**2))
    leg = height - (3. - t) if top else t
    areas = (height*t, leg*(width-t))
    ys = (height/2, height-leg/2 if top else t/2)
    zs = (t/2, (width+t)/2)
    cy, cz = (sum(a*c for a, c in zip(areas, axis))/sum(areas) for axis in (ys, zs))
    iz = sum(a*(h*h/12+(y-cy)**2) for a,h,y in zip(areas,(height,leg),ys))
    iy = sum(a*(w*w/12+(z-cz)**2) for a,w,z in zip(areas,(t,width-t),zs))
    product = sum(a*(z-cz)*(y-cy) for a,y,z in zip(areas,ys,zs))
    moment = weight/2*(length/2-d)
    if not top:  # Lower flange benchmark uses the planar option.
        return moment*max(height-cy, cy)/iz
    corners = [(0.,0.), (t,0.), (t,3.-t), (width,3.-t), (width,height), (0.,height)]
    return max(abs(moment*(iy*(y-cy)-product*(z-cz))/(iz*iy-product**2))
               for z,y in corners)


@pytest.mark.parametrize('length,width,t,yc,radius,weight,top,divisions', [
    (96.,6.,.25,4.5,1.75,570.,True,72),
    (96.,6.,.25,4.5,1.75,570.,True,144),
    (48.,3.,.125,3.,2.8,15.5,False,8),
    (48.,3.,.125,3.,2.8,15.5,False,16),
])
def test_off_center_cut_peaks(length, width, t, yc, radius, weight, top, divisions):
    m = simple_angle(length, divisions)
    m['beams'][0]['components'][0].update(h=3., w=width, t=t, flip_y=top)
    m['coils'] = [dict(new_coil(), x=length/2, y=yc, r=radius)]
    m['loading']['coil_weight'] = weight
    m['analysis'].update(coupled_bending=top, timoshenko=top)
    ref = minimize_scalar(
        lambda d: -cut_angle_reference(d, length, width, t, yc, radius, weight, top),
        bounds=(0., .8), method='bounded', options={'xatol':1.e-10})
    beam = solve_frame(m).beam_results['B1']
    peak = beam['peak_stress']
    assert peak['stress'] == pytest.approx(-ref.fun, rel=2.e-6)
    assert abs(peak['x']-length/2) == pytest.approx(ref.x, abs=1.e-5)
    assert peak['side'] == 'interior'
    assert peak['stress'] > m['materials']['frame']['Fy']
    if not top:
        # Integrating M*m/(EI) over the two legs and the cut at midspan.
        assert beam['peak_deflection']['v'] == pytest.approx(-.22018818, rel=1.e-5)
    # Both symmetric maxima must also be in the plotted/exported samples.
    for sign in (-1, 1):
        assert any(abs(row['x']-(length/2+sign*ref.x))<1.e-5
                   and row['stress'] == pytest.approx(-ref.fun, rel=2.e-6)
                   for row in beam['samples'])


def test_plate_start_retains_both_limits():
    m = simple_angle(48., 8)
    b = m['beams'][0]
    set_section_type(b, 'Section + flat bar')
    b['components'][1].update(start=21., length=13.)
    m['loads'] = [dict(id='P1', name='Load', kind='Point', beam='B1', x=24., value=-1000.)]
    beam = solve_frame(m).beam_results['B1']
    cut = [p for p in beam['samples'] if p['x']==21.]
    assert [p['side'] for p in cut] == ['left','right']
    assert cut[0]['A'] == pytest.approx(3*.375+2.625*.375)
    assert cut[1]['A']-cut[0]['A'] == pytest.approx(3*.375)
    assert beam['peak_stress'] is cut[0]
    assert cut[0]['stress'] == pytest.approx(500.*21.*2.1125/1.75968017578125, rel=2.e-6)


def restrained_angle():
    m = simple_angle(48., 8)
    m['analysis'].update(coupled_bending=True, free_lateral=False, lateral_constraints=[
        dict(id=f'L{i}', beam='B1', x=x, kind='Displacement')
        for i, x in enumerate((0.,28.,48.))])
    return m


def test_prismatic_movement_between_node_and_first_plot_station():
    m = restrained_angle()
    m['loads'] = [dict(id='P1', name='Load', kind='Point', beam='B1', x=11., value=-1000.)]
    beam = solve_frame(m).beam_results['B1']
    # Simply supported point-load influence functions, with w(28) = 0.
    assert beam['peak_lateral_deflection']['x'] == pytest.approx(12.23497986, abs=1.e-5)
    assert beam['peak_lateral_deflection']['w'] == pytest.approx(-.005315701159, rel=2.e-6)
    assert beam['peak_deflection']['x'] == pytest.approx(19.13914669, abs=1.e-5)


def test_prismatic_fiber_stress_peak_without_zero_vertical_shear():
    m = restrained_angle()
    m['analysis']['lateral_constraints'][1]['x'] = 13.
    m['loads'] = [dict(id='F1', name='UDL', kind='Uniform', beam='B1',
                       x=0., end=48., value=-1000.)]
    beam = solve_frame(m).beam_results['B1']
    # Vertical M=1000*x*(48-x)/96 and lateral M=-445.211578*13*(48-x)/48
    # on the right of the brace. Each corner stress is a quadratic in x.
    assert beam['peak_moment']['x'] == pytest.approx(24.)
    assert beam['peak_stress']['x'] == pytest.approx(26.32706147, abs=1.e-5)
    assert beam['peak_stress']['stress'] == pytest.approx(7690.018246, rel=2.e-6)
