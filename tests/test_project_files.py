"""Single-document persistence, error paths and independence between copies."""
import json
from copy import deepcopy
from pathlib import Path

import pytest

from calculation_data import capture
import projects

ROOT=Path(__file__).resolve().parents[1]


def sample():
    doc=projects.new_project('Plant / Unit 3')
    for kind in projects.KINDS:
        for name in ('Primary','Secondary'):
            doc,_=projects.put(doc,kind,name,capture(kind,{}))
    return doc


def test_project_is_one_editable_json_file():
    doc=sample()
    assert projects.filename(doc)=='Plant _ Unit 3.project.json'
    data=projects.encode(doc)
    assert json.loads(data)==projects.decode(data)==doc
    assert len(doc['calculations'])==6
    assert all(set(row)=={'id','kind','name','inputs'} for row in doc['calculations'])
    assert projects.decode(b'\xef\xbb\xbf'+data)==doc


def test_duplicate_compute_names_nested_data_and_rename():
    doc=sample()
    record=doc['calculations'][-1]
    frame=json.loads((ROOT/'tests'/'fixtures'/'two_layer_frame.json').read_text())
    updated,ident=projects.put(doc,record['kind'],'new name',frame,record['id'])
    assert ident==record['id']
    assert projects.get_record(doc,ident)==record
    other,new_id=projects.put(updated,record['kind'],projects.suggest_copy(doc,record),frame)
    assert new_id!=ident
    frame['beams'][0]['length']=0
    projects.get_record(other,new_id)['inputs']['beams'][0]['length']=87.
    assert projects.get_record(other,ident)['inputs']['beams'][0]['length']==48.
    with pytest.raises(ValueError):
        projects.put(other,record['kind'],' NEW NAME ',frame)
    assert projects.delete(other,new_id)==updated


@pytest.mark.parametrize('case', ['schema','bad_row','missing','duplicate_id','duplicate_name',
                                  'extra_key','bad_number','invalid_input','frame','bad_id'])
def test_entire_project_rejected_before_any_bad_entry_can_be_opened(case):
    doc=sample()
    before=deepcopy(doc)
    rows=doc['calculations']
    if case=='schema':doc['schema']='unknown'
    if case=='bad_row':rows.append(None)
    if case=='missing':del rows[0]['inputs']
    if case=='duplicate_id':rows[3]['id']=rows[0]['id']
    if case=='duplicate_name':rows[3]['name']='pRIMARY'
    if case=='extra_key':rows[2]['inputs']['suite_view']='shipping_frame'
    if case=='bad_number':rows[1]['inputs']['cg_tube_length']=float('nan')
    if case=='invalid_input':rows[3]['inputs']['tube_length']=-56.
    if case=='frame':rows[4]['inputs']['loading']['factor']=-1
    if case=='bad_id':rows[-1]['id']='invalid'
    with pytest.raises(ValueError):
        projects.decode(json.dumps(doc).encode())
    assert before==projects.decode(projects.encode(before))


@pytest.mark.parametrize('bad',[b'',b'{}',b'[]',b'xxxxx',b'\xff',b'{"schema":2,"schema":3}'])
def test_corrupt_files(bad):
    with pytest.raises(ValueError):
        projects.decode(bad)


def test_legacy_frame_explains_where_to_import():
    with pytest.raises(ValueError, match='Saved designs'):
        projects.decode((ROOT/'tests'/'fixtures'/'two_layer_frame.json').read_bytes())
