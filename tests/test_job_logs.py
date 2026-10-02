from fastapi.testclient import TestClient
from backend import store,worker
from backend.app import app
from backend.job_logs import event,safe_message
from tests.conftest import sign_in
from tests.test_engine import fixture_pdf


def test_failure_log_is_private_bounded_and_survives_reload(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    source=fixture_pdf(tmp_path/'source.pdf',n=1)
    with TestClient(app) as c:
        assert c.get('/api/jobs/'+'a'*32+'/logs').status_code==401
        sign_in(c)
        p=c.post('/api/projects',params={'filename':'book.pdf'},content=source.read_bytes()).json()
        job=c.post('/api/projects/'+p['id']+'/jobs',json=p['settings']).json()
        def fail(*args,**kwargs):
            raise ValueError('Bad page box in /var/private/source.pdf password=abc testing-password-only')
        monkeypatch.setattr(worker,'compose',fail)
        worker.execute_job(job['id'])
        result=c.get('/api/jobs/'+job['id']+'/logs')
        assert result.status_code==200
        log=result.json();assert log['status']=='failed'
        text='\n'.join(e['message'] for e in log['entries'])
        assert 'ValueError: Bad page box' in text
        assert 'test_job_logs.py:' in text
        assert '/var/private' not in text and 'password=abc' not in text and 'testing-password-only' not in text
        assert 'Job log' in log['error']
        for i in range(105):event(job['id'],'info',str(i))
        assert len(c.get('/api/jobs/'+job['id']+'/logs').json()['entries'])==100
        assert c.get('/api/jobs/'+'b'*32+'/logs').status_code==404
    with TestClient(app) as c:
        sign_in(c)
        assert len(c.get('/api/jobs/'+job['id']+'/logs').json()['entries'])==100
        c.delete('/api/projects/'+p['id'],headers={'Content-Length':'0'})
        with store.connect() as db:assert db.execute('SELECT COUNT(*) FROM job_events').fetchone()[0]==0


def test_safe_log_paths_and_message_limit():
    value=safe_message(r"cannot read C:\private\source.pdf; token=secret /opt/folio/test.pdf")
    assert 'C:\\private' not in value and '/opt/folio' not in value and 'token=secret' not in value
    assert len(safe_message('x'*8000))==6000
