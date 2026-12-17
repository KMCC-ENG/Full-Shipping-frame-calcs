"""Regression and closed-form checks for section inputs and cut stations."""
from pathlib import Path
import math
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from frame_engine import solve_frame
from frame_geometry import Geometry, ModelError, section_properties, shape_polygon
from frame_models import (base_model, block_example, component, four_layer_example,
                          new_beam, new_block, new_coil, new_pin, set_section_type,
                          two_layer_example, welded_example)


def simple_beam(section='Angle'):
    m=base_model()
    b=new_beam()
    set_section_type(b,section)
    m['beams']=[b]
    m['pins']=[dict(new_pin(i),x=x) for i,x in enumerate([0.,48.],1)]
    m['loads']=[dict(id='F1',name='Midspan',kind='Point',beam='B1',x=24.,value=-1000.)]
    m['analysis'].update(timoshenko=False,elements=8)
    return m,b


@pytest.mark.parametrize('make',[two_layer_example,four_layer_example,block_example,welded_example])
def test_continuity_supplied_examples(make):
    Geometry(make()).validate_continuity()


@pytest.mark.parametrize('offset',[3.,6.])
def test_butt_joint_needs_material_area_on_both_sides(offset):
    # F4. Neither an isolated common edge nor a 3 in gap transmits moment.
    m,b=simple_beam('Angle + angle')
    b['components'][0].update(length=20.)
    b['components'][1].update(start=20.,length=28.,dy=offset)
    with pytest.raises(ModelError,match=r'disconnected across x=20'):
        solve_frame(m)
    b['components'][1]['dy']=0.
    s=solve_frame(m)
    assert [p['force'] for p in s.reactions]==pytest.approx([500.,500.],abs=.001)


def test_short_internal_gap_or_overlap_cannot_be_hidden_by_mesh():
    m,b=simple_beam('Angle + angle')
    b['components'][0].update(length=20.)
    b['components'][1].update(start=20.0001,length=27.9999,dy=0.)
    with pytest.raises(ModelError,match='No component spans'):
        Geometry(m).validate_continuity()
    b['components'][1].update(start=19.9999,length=28.0001)
    with pytest.raises(ModelError,match='overlaps'):
        Geometry(m).validate_continuity()


def test_cut_removes_only_bridge_at_join():
    m,b=simple_beam('Angle + angle')
    # Equal-depth angles share a top flange only. A coil at their junction
    # removes this common material while leaving a separate web on each side.
    b['components'][0].update(length=20.,flip_y=True)
    b['components'][1].update(start=20.,length=28.,dy=0.,flip_y=True,flip_z=True)
    Geometry(m).validate_continuity()
    m['coils']=[dict(new_coil(),x=20.,y=3.,r=.5)]
    with pytest.raises(ModelError,match='no common material'):
        Geometry(m).validate_continuity()


def test_block_attachment_checked_away_from_its_centre():
    m,b=simple_beam('Section + flat bar')
    b['components']=[component('Flat bar',1.,2.),component('Flat bar',1.,1.)]
    b['components'][1].update(start=22.,length=4.,dy=1.)
    q=dict(new_block(),beam='B1',x=24.,length=6.,y=2.,depth=1.,z=.5,height=.5)
    m['blocks']=[q]
    with pytest.raises(ModelError,match='disconnected'):
        Geometry(m).validate_continuity()
    q['length']=4.
    Geometry(m).validate_continuity()
    q['y']=1.9
    with pytest.raises(ModelError,match='overlaps'):
        Geometry(m).validate_continuity()
    q['y']=2.
    m['blocks'].append(dict(q,id='P2',name='Block 2'))
    with pytest.raises(ModelError,match='overlaps'):
        Geometry(m).validate_continuity()


@pytest.mark.parametrize('key,value',[
    ('A',9.1),('As',2.5),('I',1000.),('width',0.),
])
def test_reject_impossible_planar_properties(key,value):
    m,b=simple_beam('Custom properties')
    b['manual'][key]=value
    with pytest.raises(ModelError,match=f'manual {key}'):
        Geometry(m).validate_continuity()


@pytest.mark.parametrize('key,value',[('Iyy',10.),('Izy',2.),('Asz',3.)])
def test_check_coupled_bounds_and_use_actual_edge_distances(key,value):
    m,b=simple_beam('Custom properties')
    m['analysis'].update(coupled_bending=True,timoshenko=True)
    p=b['manual']
    p.update(width=.1,cleft=1.,cright=1.,Iyy=1.,Izy=-.25,Asz=1.)
    Geometry(m).validate_continuity()
    p[key]=value
    with pytest.raises(ModelError,match='manual'):
        Geometry(m).validate_continuity()


def test_fillet_plus_inward_arc_closed_form():
    # The exact payload shape asserted in test_editor.mjs. Compare to a
    # 2 in square minus a semicircle and the material outside a quarter circle.
    shape=dict(type='polygon',points=[[0,0],[2,0],[2,1.75],[1.75,2],[0,2]],
               arcs={'0':dict(r=1.,clockwise=True),'2':dict(r=.25,clockwise=False)})
    r=.25;yc=2-r
    removed=r*r*(1-math.pi/4)
    A=4-math.pi/2-removed
    Q=4-2/3-(yc*removed+r**3/6)
    I=16/3-math.pi/8-(yc*yc*removed+yc*r**3/3+r**4*(1/3-math.pi/16))-Q*Q/A
    for n,tol in [(128,.0013),(512,.00008)]:
        s=section_properties(shape_polygon(shape,n))
        assert s.A==pytest.approx(A,rel=tol)
        assert s.I==pytest.approx(I,rel=tol)
        assert s.S==pytest.approx(I*A/Q,rel=tol)
        assert 12000/s.S>45000.


def test_dangling_arc_and_oversized_radius_are_not_silently_lost():
    with pytest.raises(ModelError,match='curved edge'):
        shape_polygon(dict(type='polygon',points=[[0,0],[2,0],[2,2]],arcs={'3':{'r':2.}}))
    with pytest.raises(ModelError,match='fillet'):
        shape_polygon(dict(type='rectangle',w=1.,h=1.,radius=1.))


def test_inner_wall_transitions_respect_active_length_and_cut_setting():
    m,b=simple_beam('HSS')
    b['components'][0].update(start=24.,length=24.)
    m['coils']=[dict(new_coil(),x=24.,y=4.,r=1.)]
    dx=math.sqrt(1-.25**2)
    stations=Geometry(m).critical_x()
    assert 24.+dx in stations
    assert 24.-dx not in stations
    b['auto_cut']=False
    assert 24.+dx not in Geometry(m).critical_x()


def test_deep_cut_refines_flexibility_and_captures_off_centre_peak():
    m,b=simple_beam()
    b['components'][0]['t']=.125
    m['coils']=[dict(new_coil(),x=24.,y=3.,r=2.8)]
    m['loads']=[]
    m['loading'].update(coil_weight=15.5,frames=1)
    assert {21.9,22.6,23.3,24.7,25.4,26.1}.issubset(Geometry(m).critical_x())
    # Reference from two rectangular legs and virtual work under the point load.
    for count in (8,16):
        result=solve_frame(m,count).beam_results['B1']
        assert result['peak_deflection']['v']==pytest.approx(-.22018818,rel=1e-5)
        assert result['peak_stress']['stress']==pytest.approx(44865.36,rel=2e-6)
        assert abs(result['peak_stress']['x']-24.)==pytest.approx(.46006,abs=1e-4)
