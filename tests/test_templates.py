from fastapi.testclient import TestClient
from backend import store
from backend.app import app
from backend.engine import Settings
from tests.conftest import sign_in
from tests.test_engine import fixture_pdf

def test_template_snapshot_upload_and_persistence(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    source=fixture_pdf(tmp_path/'book.pdf',n=3)
    settings=Settings(schema_version=2,grid_mode='manual',rows=2,cols=1,
        orientation='rotated',workflow='saddle',saddle_manual_grid=True,
        trim_w=140,trim_h=210,sheet_w=330,sheet_h=480,margin=7,
        edge_bleed=True,bleed_mode='manual',bleed_top=3,use_inside=False,
        offset_x=1.2,stock='white',copies=2,override_layout=True).model_dump()
    with TestClient(app) as c:
        sign_in(c)
        result=c.post('/api/templates',json={'name':'  Kitap şablonu  ','settings':settings})
        assert result.status_code==201,result.text
        template=result.json();expected={**settings,'override_layout':False}
        assert template['name']=='Kitap şablonu' and template['settings']==expected
        upload=c.post('/api/projects',params={'filename':'book.pdf','template_id':template['id']},content=source.read_bytes())
        assert upload.status_code==201,upload.text
        project=upload.json()
        assert project['settings']==expected
        assert project['inspection']['trim_w']!=expected['trim_w']
        # A preset mismatch must remain visible; upload accepts it without scaling or overriding.
        assert c.post(f"/api/projects/{project['id']}/layout",json=expected).status_code==422
        assert (store.DATA/project['id']/'source.pdf').read_bytes()==source.read_bytes()
        c.put(f"/api/projects/{project['id']}",json={'name':'Other','settings':{**expected,'margin':10}}).raise_for_status()
        c.delete(f"/api/projects/{project['id']}",headers={'Content-Length':'0'}).raise_for_status()
        assert c.get('/api/templates').json()[0]['settings']==expected
    with TestClient(app) as c:
        sign_in(c)
        assert c.get('/api/templates').json()[0]['id']==template['id']

def test_template_validation_and_security(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    with TestClient(app) as c:
        assert c.get('/api/templates').status_code==401
        sign_in(c)
        payload={'name':'Test','settings':Settings().model_dump()}
        assert c.post('/api/templates',json=payload,headers={'X-CSRF-Token':'wrong'}).status_code==403
        assert c.post('/api/templates',json=payload).status_code==201
        assert c.post('/api/templates',json={**payload,'name':' test '}).status_code==409
        for name in ['   ','Bad\nname']:
            assert c.post('/api/templates',json={**payload,'name':name}).status_code==422
        assert c.post('/api/templates',json={**payload,'settings':{'rows':999}}).status_code==422
        for id in ['../private','a'*32]:
            assert c.post('/api/projects',params={'filename':'book.pdf','template_id':id},content=b'%PDF').status_code==404
        assert c.get('/api/projects').json()==[]

def test_template_rename_delete(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    with TestClient(app) as c:
        assert c.put('/api/templates/'+'a'*32,json={'name':'X'},headers={'X-Folio-Request':'1'}).status_code==401
        sign_in(c)
        first=c.post('/api/templates',json={'name':'First','settings':Settings().model_dump()}).json()
        second=c.post('/api/templates',json={'name':'Second','settings':Settings().model_dump()}).json()
        path='/api/templates/'+first['id']
        assert c.put(path,json={'name':'Other'},headers={'X-CSRF-Token':'wrong'}).status_code==403
        assert c.delete(path,headers={'Content-Length':'0','X-CSRF-Token':'wrong'}).status_code==403
        assert c.put(path,json={'name':' second '}).status_code==409
        for name in ['   ','Bad\nName','x'*161]:
            assert c.put(path,json={'name':name}).status_code==422
        renamed=c.put(path,json={'name':' Renamed '})
        assert renamed.status_code==200
        assert renamed.json()=={**first,'name':'Renamed'}
        source=fixture_pdf(tmp_path/'book.pdf',n=3)
        project=c.post('/api/projects',params={'filename':'book.pdf','template_id':first['id']},content=source.read_bytes()).json()
        assert c.delete(path,headers={'Content-Length':'0'}).status_code==200
        assert c.delete(path,headers={'Content-Length':'0'}).status_code==404
        assert c.put(path,json={'name':'Gone'}).status_code==404
        assert c.get('/api/templates').json()==[second]
        assert c.get('/api/projects/'+project['id']).json()['settings']==project['settings']
        assert (store.DATA/project['id']/'source.pdf').read_bytes()==source.read_bytes()
