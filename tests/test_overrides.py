import pytest
import pikepdf
from backend.engine import Settings,recommend,make_plan,compose,inspect_pdf,marks_commands,PT
from tests.test_engine import fixture_pdf

def setup(**changes):
    return Settings(**(dict(schema_version=2,trim_w=140,trim_h=210,sheet_w=285,sheet_h=440,margin=0,orientation='upright',crop_marks=False,crosses=False)|changes))

def info():return dict(page_count=8,trim_w=140,trim_h=210,detected_bleed=0,available_bleed=0)

def test_marks_do_not_change_grid_or_positions():
    base=recommend(info(),setup())
    assert base['selected']['nup']==4
    assert recommend(info(),setup(crop_marks=True,crosses=True))['selected']['nup']==2
    s=setup(crop_marks=True,crosses=True,center_cross=True,marks_no_layout=True)
    marked=recommend(info(),s)
    assert marked['selected']==base['selected']
    assert marked['fit_terms']['mark_reserve']==0
    assert make_plan(info(),s)['sides']==make_plan(info(),setup())['sides']
    assert ' re W n ' in marks_commands(s,marked['selected'],True)

def test_override_exports_exact_sheet_with_warning(tmp_path):
    source=fixture_pdf(tmp_path/'source.pdf',n=8,w=140,h=210)
    data=inspect_pdf(source)
    s=setup(grid_mode='manual',rows=2,cols=2,sheet_w=270)
    with pytest.raises(ValueError,match='GRID_FIT'):make_plan(data,s)
    forced=s.model_copy(update={'override_layout':True})
    plan=make_plan(data,forced)
    assert plan['selected']['nup']==4
    assert plan['validation_overridden']
    assert plan['validation_warnings'][0].startswith('GRID_FIT')
    assert 'high chance' in plan['instructions'][0]
    output=tmp_path/'forced.pdf';compose(source,output,forced,data,plan)
    with pikepdf.open(output) as pdf:
        assert len(pdf.pages)==2
        assert float(pdf.pages[0].mediabox[2])/PT==pytest.approx(270,abs=.001)
        assert float(pdf.pages[0].mediabox[3])/PT==pytest.approx(440,abs=.001)
        assert len(pdf.pages[0].Resources.XObject)>0

def test_override_trim_and_missing_bleed():
    s=setup(trim_w=141,bleed_mode='manual',bleed=3,override_layout=True)
    plan=make_plan(info(),s)
    assert any(v.startswith('TRIM_MISMATCH') for v in plan['validation_warnings'])
    assert any(v.startswith('BLEED_BOUNDS') for v in plan['validation_warnings'])
    assert plan['bleed']==0

@pytest.mark.parametrize('changes,code',[
    ({'workflow':'repeat','repeat_page':9},'PAGE_RANGE'),
    ({'workflow':'saddle','signature_pages':3},'SADDLE_SETTINGS'),
    ({'workflow':'multi_up','copies':1000,'rows':1,'cols':1,'grid_mode':'manual'},'JOB_LIMIT'),
])
def test_override_keeps_mandatory_checks(changes,code):
    data=info()
    if code=='JOB_LIMIT':data['page_count']=10002
    with pytest.raises(ValueError,match=code):make_plan(data,setup(override_layout=True,**changes))

def test_override_auto_tiny_sheet_is_bounded():
    plan=make_plan(info(),setup(sheet_w=50,sheet_h=50,override_layout=True))
    assert plan['selected']['nup']==1
    assert plan['validation_warnings']

def test_override_api_snapshot_and_pdfx_guard(tmp_path,monkeypatch):
    from fastapi.testclient import TestClient
    from backend import store,worker
    from backend.app import app
    from tests.conftest import sign_in
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    source=fixture_pdf(tmp_path/'source.pdf',n=8,w=140,h=210)
    with TestClient(app) as client:
        sign_in(client)
        p=client.post('/api/projects?filename=source.pdf',content=source.read_bytes(),headers={'Content-Type':'application/pdf'}).json()
        s=setup(grid_mode='manual',rows=2,cols=2,sheet_w=270).model_dump()
        endpoint=f'/api/projects/{p["id"]}/jobs'
        assert client.post(endpoint,json=s).status_code==422
        forced={**s,'override_layout':True}
        assert client.post(endpoint,json={**forced,'output':'pdfx1a'}).status_code==422
        r=client.post(endpoint,json=forced)
        assert r.status_code==202,r.text
        assert worker.run_once()
        job=client.get('/api/jobs/'+r.json()['id']).json()
        assert job['status']=='complete',job
        assert job['settings']['override_layout']
        assert job['plan']['validation_overridden']
        assert job['plan']['validation_warnings']
        assert client.get('/api/jobs/'+job['id']+'/file').content.startswith(b'%PDF')

