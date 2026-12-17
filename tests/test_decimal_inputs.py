"""Fraction parsing and conversion through live Streamlit widget callbacks."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from decimal_inputs import display, parse_number
from field_checks import enter

ROOT=Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('text,value',[
    ('1-1/4',1.25), ('1+1/4',1.25), ('1 1/4',1.25), ('1.25',1.25), ('5/4',1.25),
    ('1/4',.25), ('-1-1/4',-1.25), ('-1+1/4',-1.25), ('−1 1/4',-1.25),
    ('-.35',-.35), (' +2 - 3 / 8 ',2.375), ('0',0.), ('0.0',0.), ('1e-6',.000001),
    ('1/3',1/3), ('1-5/4',2.25), ('-0-1/16',-.0625)])
def test_fraction_notation(text,value):
    assert parse_number(text)==value
    assert parse_number(display(value))==value


@pytest.mark.parametrize('bad',['1/0','1-1/0','', '1+2','3-4','1.2/3','8/4/2','2+3.2/4',
                                '1+-2/3','-1--2/3','2/−5','1e500','1e-500','nan','∞','1.2 in','2*3'])
def test_bad_inputs(bad):
    with pytest.raises(ValueError):
        parse_number(bad)


def test_required_and_optional_bounds():
    assert parse_number('',optional=True) is None
    with pytest.raises(ValueError):parse_number('1-1/2',maximum=1.)
    with pytest.raises(ValueError):parse_number('-1/2',minimum=0.)


@pytest.mark.parametrize('module,key',[
    ('tube_cg_calculator','cg_tube_length'),('beam_stress_calculator','tube_length'),
    ('shipping_frame_calculator','sf_load_factor')])
def test_live_input_across_calculators(module,key):
    app=AppTest.from_file(str(ROOT/(module+'.py')),default_timeout=60).run()
    def change(text):
        enter(app,key,text).run()
        assert not app.exception
        return app.text_input(key=key+'__text').value
    assert change('1-1/4')=='1.25'
    assert change('1+1/4')=='1.25'
    assert change('1/0')=='1/0'
    assert app.error and not app.metric and not app.get('plotly_chart')
    assert change('3/8')=='0.375'
    assert not app.error
    assert change('1/3')==str(1/3)
    assert app.session_state[key]==1/3
    assert change('1.00')=='1'
    app.button(key=key+'__plus').click().run()
    app.button(key=key+'__minus').click().run()
    assert app.text_input(key=key+'__text').value=='1'


def test_reset_also_discards_invalid_text_when_previous_model_field_was_blank():
    app=AppTest.from_file(str(ROOT/"beam_stress_calculator.py"),default_timeout=60).run()
    enter(app,"tube_length","1/0").run()
    assert app.error
    app.button(key="reset_inputs").click().run()
    assert not app.exception and not app.error
    assert app.text_input(key="tube_length__text").value==""
