from fastapi.testclient import TestClient
from backend import store
from backend.app import app
from tests.conftest import sign_in
from tests.test_engine import fixture_pdf

def test_distance_geometry_matches_export_and_never_enables_override(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    pdf=fixture_pdf(tmp_path/'book.pdf',n=8)
    with TestClient(app) as c:
        sign_in(c)
        p=c.post('/api/projects?filename=book.pdf',content=pdf.read_bytes()).json()
        s={**p['settings'],'sheet_w':330,'sheet_h':480,'orientation':'upright','gutter_x':10,'gutter_y':3}
        base=f"/api/projects/{p['id']}"
        normal=c.post(base+'/layout',json=s).json()
        drawing=c.post(base+'/distances',json=s)
        assert drawing.status_code==200,drawing.text
        assert drawing.json()['selected']==normal['selected']
        invalid={**s,'margin':100}
        assert c.post(base+'/layout',json=invalid).status_code==422
        drawing=c.post(base+'/distances',json=invalid)
        assert drawing.status_code==200 and drawing.json()['validation_warnings']
        assert c.post(base+'/jobs',json=invalid).status_code==422
        assert c.get(base).json()['settings']==p['settings']
        assert c.get(base+'/jobs').json()==[]
        assert c.post(base+'/distances',json=s,headers={'X-CSRF-Token':'bad'}).status_code==403
