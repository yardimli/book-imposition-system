from fastapi.testclient import TestClient
from backend import store
from backend.app import app
from tests.conftest import sign_in
from tests.test_engine import fixture_pdf


def test_only_real_project_edits_change_updated(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    source=fixture_pdf(tmp_path/'book.pdf',n=1)
    with TestClient(app) as c:
        sign_in(c)
        project=c.post('/api/projects',params={'filename':'book.pdf'},content=source.read_bytes()).json()
        path='/api/projects/'+project['id']
        before=project['updated']
        monkeypatch.setattr(store,'now',lambda:'2030-01-01T00:00:00+00:00')
        assert c.get(path).json()['updated']==before
        payload={'name':project['name'],'settings':project['settings']}
        assert c.put(path,json=payload).json()['updated']==before
        # Whitespace and numeric JSON formatting are not substantive changes.
        payload['name']=' '+project['name']+' '
        payload['settings']['margin']=float(payload['settings']['margin'])
        assert c.put(path,json=payload).json()['updated']==before
        payload['settings']['margin']+=1
        edited=c.put(path,json=payload).json()
        assert edited['updated']=='2030-01-01T00:00:00+00:00'
        monkeypatch.setattr(store,'now',lambda:'2030-01-02T00:00:00+00:00')
        assert c.put(path,json=payload).json()['updated']==edited['updated']
        payload['name']='Renamed book'
        assert c.put(path,json=payload).json()['updated']=='2030-01-02T00:00:00+00:00'
        assert c.get('/api/projects').json()[0]['created']==project['created']
