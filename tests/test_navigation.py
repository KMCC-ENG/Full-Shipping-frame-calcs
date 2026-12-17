"""Run the project UI, including changing calculators and restoring saved inputs."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
from field_checks import enter, shown
from frame_models import two_layer_example
from projects import decode, encode, put

APP = Path(__file__).resolve().parents[1] / "app.py"


def click(app, key):
    app.button(key=key).click().run()
    assert not app.exception, [e.message for e in app.exception]


def landing():
    app = AppTest.from_file(str(APP), default_timeout=90).run()
    assert [b.label for b in app.button]==["OK"]
    click(app,"suite_disclaimer_ok")
    assert not any(b.key.startswith("open_") for b in app.button)
    return app


def start(name="Assembly A"):
    app = landing()
    app.text_input(key="suite_project_name").set_value(name)
    click(app,"suite_create")
    assert app.session_state.suite_project["name"]==name
    return app


def records(app):
    return app.session_state.suite_project['calculations']


def save(app,name,as_copy=False):
    app.text_input(key="editing_name").set_value(name)
    click(app,"suite_save_as" if as_copy else "suite_save")
    assert app.session_state.suite_view!="home"
    assert app.session_state.editing_id
    return app.session_state.editing_id


def test_project_required_disclaimer_once_and_switching_clears_data():
    app=landing()
    click(app,'suite_create')
    assert app.error and 'suite_project' not in app.session_state
    app.text_input(key='suite_project_name').set_value('Model A')
    click(app,'suite_create')
    for name in ("coil_cg", "tube_load", "shipping_frame"):
        click(app, f"open_{name}")
        assert not any(b.label=="OK" for b in app.button)
        if name=="shipping_frame":
            for reset in ('sf_reset_design','sf_reset_loading','sf_reset_material','sf_reset_analysis'):
                click(app,reset)
                assert app.session_state.suite_disclaimer_accepted
        save(app,"Case 1")
        click(app,"suite_home")
    assert len(records(app))==3
    click(app,'suite_projects')
    click(app,'suite_stay')
    assert len(records(app))==3
    click(app,'suite_projects')
    click(app,'suite_close_confirm')
    assert app.session_state.suite_disclaimer_accepted
    app.text_input(key='suite_project_name').set_value('Model B')
    click(app,'suite_create')
    assert records(app)==[]


def test_saved_draft_new_tube_and_cg_are_independent():
    app=start()
    click(app,"open_tube_load")
    click(app,"add_force")
    enter(app,"tube_length","304-1/2")
    enter(app,"force_1_magnitude",130.44)
    tube=save(app,"Tube 1")
    click(app,"suite_home")
    click(app,"open_tube_load")
    assert shown(app,"tube_length") is None
    assert not app.session_state.force_ids
    enter(app,"tube_length",123.)
    second=save(app,"Tube 2")
    click(app,"suite_home")
    click(app,"open_coil_cg")
    click(app,"cg_add_weight")
    enter(app,"cg_tube_length",120.)
    enter(app,"cg_tube_weight",24.)
    app.text_input(key="cg_weight_1_name").set_value("Left fitting")
    enter(app,"cg_weight_1_magnitude",16.)
    enter(app,"cg_weight_1_position",-10.)
    cg=save(app,"First CG")
    assert app.metric[2].value=="32 in"
    enter(app,"cg_tube_length",130.)
    copy=save(app,"Second CG",True)
    assert cg!=copy
    click(app,"suite_home")
    click(app,"file_"+tube)
    assert shown(app,"tube_length")==304.5
    assert shown(app,"force_1_magnitude")==130.44
    assert shown(app,"force_1_position") is None
    assert shown(app,"support_a") is None
    click(app,"reset_inputs")
    click(app,"suite_home")
    click(app,"suite_discard")
    click(app,"file_"+cg)
    assert shown(app,"cg_tube_length")==120.
    assert app.text_input(key="cg_weight_1_name").value=="Left fitting"
    assert app.metric[2].value=="32 in"
    click(app,"suite_home")
    click(app,"file_"+second)
    assert shown(app,"tube_length")==123.
    assert len(records(app))==4


def test_revise_save_as_rename_duplicate_and_confirm_delete():
    app=start()
    click(app,"open_tube_load")
    enter(app,"tube_od",'1-1/4')
    one=save(app,"Line 1")
    enter(app,"tube_od",'1+1/2')
    click(app,"suite_save_as")
    app.text_input(key="editing_copy").set_value("Line 2")
    click(app,"suite_save_copy")
    assert len(records(app))==2
    two=app.session_state.editing_id
    assert records(app)[0]['inputs']['tube_od']==1.25
    assert records(app)[1]['inputs']['tube_od']==1.5
    enter(app,"tube_od",'2 3/8')
    click(app,"suite_save")
    assert records(app)[1]['inputs']['tube_od']==2.375
    click(app,"suite_home")
    click(app,"duplicate_"+one)
    click(app,"suite_confirm")
    three=records(app)[2]['id']
    assert records(app)[2]['inputs']['tube_od']==1.25
    click(app,"rename_"+three)
    app.text_input(key="suite_new_name").set_value('line 2')
    click(app,"suite_confirm")
    assert app.error and len(records(app))==3
    app.text_input(key="suite_new_name").set_value('Line 3')
    click(app,"suite_confirm")
    assert records(app)[2]['name']=='Line 3'
    click(app,"delete_"+two)
    click(app,"suite_cancel")
    assert len(records(app))==3
    click(app,"delete_"+two)
    click(app,"suite_confirm")
    assert [r['id'] for r in records(app)]==[one,three]


def test_saved_result_recalculation_and_project_file_round_trip():
    app=start()
    model=two_layer_example()
    model["analysis"]["elements"]=16
    project,frame=put(app.session_state.suite_project,'shipping_frame','Design A',model)
    app.session_state.suite_project=project
    app.run()
    click(app,"file_"+frame)
    frame_metrics=[m.value for m in app.metric]
    assert len(frame_metrics)==4
    click(app,"suite_home")
    click(app,"open_tube_load")
    click(app,"add_force")
    for key,value in {"tube_length":305.625, "support_a":100.625, "support_b_offset":12.,
                      "tube_od":3.96875, "tube_id":3.219, "tube_weight":370.,
                      "force_1_magnitude":130.44, "force_1_position":305.625}.items():
        enter(app,key,value)
    tube=save(app,"Loaded tube")
    tube_metrics=[m.value for m in app.metric]
    assert '6,129.07' in tube_metrics[1]
    click(app,'suite_home')
    click(app,'open_coil_cg')
    click(app,'cg_load_example')
    assert app.metric[0].value=='1,466 lbf'
    cg=save(app,'Test CG')
    payload=encode(app.session_state.suite_project)
    other=start()
    other.session_state.suite_project=decode(payload)
    other.run()
    click(other,"file_"+tube)
    assert [m.value for m in other.metric]==tube_metrics
    click(other,"suite_home")
    click(other,"file_"+frame)
    assert [m.value for m in other.metric]==frame_metrics
    assert other.number_input(key='sf_mesh').value==16
    click(other,"suite_home")
    click(other,"file_"+cg)
    assert other.metric[0].value=='1,466 lbf'


def test_save_incomplete_frame_with_radius_and_reuse_deleted_ids():
    app=start()
    click(app,'open_shipping_frame')
    click(app,'sf_add_beam')
    click(app,'sf_add_beam')
    click(app,'sf_add_rod')
    app.checkbox(key='sf_rod_T1_radius_mode').check().run()
    enter(app,'sf_rod_T1_radius','.375').run()
    enter(app,'sf_beam_B1_length',53.).run()
    click(app,'sf_add_coil')
    enter(app,'sf_coil_C1_x','8 1/2')
    first=save(app,"Frame A")
    enter(app,'sf_coil_C1_x',16.)
    second=save(app,'Frame B',True)
    click(app,'suite_home')
    click(app,'file_'+first)
    assert app.checkbox(key='sf_rod_T1_radius_mode').value
    assert shown(app,'sf_rod_T1_radius')==.375
    assert app.session_state.sf_model['rods'][0]['diameter']==.75
    assert shown(app,'sf_beam_B1_length')==53.
    assert shown(app,'sf_beam_B1_x') is None
    assert shown(app,'sf_coil_C1_x')==8.5
    click(app,'sf_coil_C1_del')
    click(app,'sf_add_coil')
    assert shown(app,'sf_coil_C1_x') is None
    click(app,'suite_save')
    click(app,'suite_home')
    click(app,'file_'+second)
    assert shown(app,'sf_coil_C1_x')==16.


def test_session_isolation_dirty_guard_and_invalid_input():
    app=start()
    click(app,"open_tube_load")
    enter(app,"tube_length",222.)
    click(app,"suite_home")
    click(app,"suite_edit")
    assert shown(app,'tube_length')==222.
    enter(app,'tube_length','2/0')
    app.text_input(key='editing_name').set_value('Bad input')
    click(app,'suite_save')
    assert app.error and not app.metric and not records(app)
    other=start()
    click(other,'open_tube_load')
    assert shown(other,'tube_length') is None
    enter(other,'tube_length',333.).run()
    enter(app,'tube_length',222.).run()
    assert shown(app,'tube_length')==222.
