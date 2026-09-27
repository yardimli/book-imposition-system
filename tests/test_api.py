import json
from fastapi.testclient import TestClient
from backend import store,worker
from backend.app import app
from tests.test_engine import fixture_pdf
from tests.conftest import sign_in

def test_project_lifecycle(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    source=fixture_pdf(tmp_path/'interior.pdf',n=17)
    with TestClient(app) as client:
        sign_in(client)
        r=client.post('/api/projects?filename=interior.pdf',content=source.read_bytes(),headers={'Content-Type':'application/pdf'})
        assert r.status_code==201,r.text
        p=r.json();id=p['id'];s=p['settings']
        assert client.post(f'/api/projects/{id}/layout',json=s).status_code==200
        rejected=client.post(f'/api/projects/{id}/jobs',json={**s,'output':'pdfx1a'})
        assert rejected.status_code==422
        r=client.post(f'/api/projects/{id}/jobs',json=s);assert r.status_code==202,r.text
        job=r.json()
        assert worker.run_once()
        j=client.get('/api/jobs/'+job['id']).json()
        assert j['status']=='complete',j
        assert j['manifest']['source_sha256']==p['inspection']['sha256']
        pdf=client.get('/api/jobs/'+j['id']+'/file');assert pdf.content.startswith(b'%PDF')
        repeat=client.get('/api/jobs/'+j['id']+'/file');assert repeat.content==pdf.content
        assert client.get('/api/jobs/'+j['id']+'/manifest').status_code==200
        updated={**s,'margin':8}
        assert client.put(f'/api/projects/{id}',json={'name':'Changed','settings':updated}).status_code==200
        assert client.get('/api/jobs/'+j['id']).json()['settings']['margin']==5
        assert client.delete(f'/api/projects/{id}',headers={'Content-Length':'0'}).status_code==200
        assert not (store.DATA/id).exists()
        assert client.get('/api/jobs/'+j['id']).status_code==404

def test_invalid_upload_cleanup(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    with TestClient(app) as client:
        sign_in(client)
        assert client.post('/api/projects?filename=bad.pdf',content=b'not pdf').status_code==422
        assert client.get('/api/projects').json()==[]
        assert len([v for v in store.DATA.iterdir() if v.is_dir()])==0
