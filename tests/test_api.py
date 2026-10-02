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

def test_v2_snapshots_and_legacy_downloads(tmp_path,monkeypatch):
    from urllib.parse import unquote
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    source=fixture_pdf(tmp_path/'interior.pdf',n=9)
    with TestClient(app) as client:
        sign_in(client)
        p=client.post('/api/projects?filename=interior.pdf',content=source.read_bytes(),headers={'Content-Type':'application/pdf'}).json()
        id=p['id'];s={**p['settings'],'sheet_w':300,'sheet_h':450,'grid_mode':'manual','rows':2,'cols':2,'crop_marks':False,'crosses':False}
        assert s['schema_version']==2
        client.put(f'/api/projects/{id}',json={'name':'Türkçe Kitap','settings':s}).raise_for_status()
        jobs=[]
        for workflow in ('sequential','multi_up','saddle','repeat'):
            r=client.post(f'/api/projects/{id}/jobs',json={**s,'workflow':workflow,'copies':4 if workflow=='multi_up' else 1})
            assert r.status_code==202,r.text
            assert worker.run_once()
            j=client.get('/api/jobs/'+r.json()['id']).json();assert j['status']=='complete',j
            jobs.append(j)
            f=client.get('/api/jobs/'+j['id']+'/file')
            assert 'Türkçe Kitap_BookCoverZone_IMPOSITION.pdf' in unquote(f.headers['content-disposition'])
        client.put(f'/api/projects/{id}',json={'name':'Renamed','settings':s}).raise_for_status()
        assert client.get('/api/jobs/'+jobs[0]['id']+'/file').status_code==404
        assert len(client.get(f'/api/projects/{id}/jobs').json())==1
        old=client.get('/api/jobs/'+jobs[-1]['id']+'/file')
        assert 'Türkçe Kitap_BookCoverZone_IMPOSITION.pdf' in unquote(old.headers['content-disposition'])
        assert jobs[-1]['manifest']['download_filename']=='Türkçe Kitap_BookCoverZone_IMPOSITION.pdf'
        # Old raw settings and old export naming remain supported without source changes.
        legacy={k:v for k,v in s.items() if k not in ('schema_version',)}
        with store.connect() as db:
            db.execute('UPDATE projects SET settings=? WHERE id=?',(json.dumps(legacy),id))
            plan={k:v for k,v in jobs[-1]['plan'].items() if k!='download_filename'}
            db.execute('UPDATE jobs SET plan=? WHERE id=?',(json.dumps(plan),jobs[-1]['id']))
        assert client.get(f'/api/projects/{id}').status_code==200
        assert 'interior-' in client.get('/api/jobs/'+jobs[-1]['id']+'/file').headers['content-disposition']
