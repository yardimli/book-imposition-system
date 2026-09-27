import subprocess
import time
import pytest
import pikepdf
from fastapi.testclient import TestClient
from backend import config,store,auth,process_runner
from backend.app import app
from backend.engine import inspect_pdf
from tests.conftest import sign_in
from tests.test_engine import fixture_pdf

def test_authentication_and_csrf(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    with TestClient(app) as c:
        for path in ['/api/projects','/api/health','/api/jobs/'+'a'*32+'/file','/api/projects/'+'a'*32+'/source']:
            assert c.get(path).status_code==401
        assert c.post('/api/auth/login',json={'username':'admin','password':'wrong'}).status_code==403
        assert c.post('/api/auth/login',json={'username':'admin','password':'wrong'},headers={'X-Folio-Request':'1','Origin':'https://evil.example'}).status_code==403
        sign_in(c)
        token=c.cookies.get(auth.COOKIE)
        assert c.get('/api/projects').status_code==200
        assert c.post('/api/auth/logout',headers={'X-CSRF-Token':'wrong'}).status_code==403
        assert c.get('/api/projects/not-a-uuid/source').status_code==404
        assert c.post('/api/auth/logout').status_code==200
        c.cookies.set(auth.COOKIE,token)
        assert c.get('/api/projects').status_code==401

def test_rotation_expiry_and_cookie(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    with TestClient(app) as c:
        sign_in(c)
        with store.connect() as db: db.execute('UPDATE sessions SET seen=?',(time.time()-1900,))
        assert c.get('/api/projects').status_code==401
        sign_in(c)
        monkeypatch.setenv('FOLIO_PASSWORD','a-new-password-1234');config.values.cache_clear()
        assert c.get('/api/projects').status_code==401
        monkeypatch.setenv('FOLIO_PASSWORD','');config.values.cache_clear()
        assert c.get('/api/projects').status_code==503

def test_rate_limit_and_validation(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    with TestClient(app) as c:
        c.headers['X-Folio-Request']='1'
        for _ in range(10):assert c.post('/api/auth/login',json={'username':'admin','password':'wrong'}).status_code==401
        assert c.post('/api/auth/login',json={'username':'admin','password':'wrong'}).status_code==429
        marker='private-password-'*30
        r=c.post('/api/auth/login',json={'username':'admin','password':marker})
        assert r.status_code==422 and marker not in r.text

def test_https_cookie(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    monkeypatch.setenv('FOLIO_ORIGIN','https://testserver');config.values.cache_clear()
    with TestClient(app,base_url='https://testserver') as c:
        r=c.post('/api/auth/login',json={'username':'admin','password':'testing-password-only'},headers={'X-Folio-Request':'1'})
        assert r.status_code==200
        cookie=r.headers['set-cookie'].lower()
        assert 'secure' in cookie and 'httponly' in cookie and 'samesite=strict' in cookie

def test_username_required_and_configurable(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    monkeypatch.delenv('FOLIO_USERNAME');config.values.cache_clear()
    with TestClient(app) as c:
        c.headers['X-Folio-Request']='1'
        assert c.post('/api/auth/login',json={'password':'testing-password-only'}).status_code==422
        wrong=c.post('/api/auth/login',json={'username':'other','password':'testing-password-only'})
        assert wrong.status_code==401
        assert wrong.json()['detail']=='Incorrect username or password.'
        sign_in(c)
        monkeypatch.setenv('FOLIO_USERNAME','printer');config.values.cache_clear()
        assert c.get('/api/projects').status_code==401
        assert c.post('/api/auth/login',json={'username':'admin','password':'testing-password-only'}).status_code==401
        assert c.post('/api/auth/login',json={'username':'Printer','password':'testing-password-only'}).status_code==401
        assert c.post('/api/auth/login',json={'username':'printer','password':'testing-password-only'}).status_code==200

def test_active_pdf_rejected(tmp_path):
    path=fixture_pdf(tmp_path/'active.pdf',n=1)
    with pikepdf.open(path,allow_overwriting_input=True) as pdf:
        pdf.Root.OpenAction=pikepdf.Dictionary(S=pikepdf.Name('/JavaScript'),JS='app.alert(1)')
        pdf.save(path)
    with pytest.raises(ValueError):inspect_pdf(path)

def test_process_timeout_and_secret_exclusion(monkeypatch):
    def timeout(*args,**kwargs):
        assert 'FOLIO_PASSWORD' not in kwargs['env']
        assert 'FOLIO_SESSION_SECRET' not in kwargs['env']
        assert not kwargs.get('shell',False)
        raise subprocess.TimeoutExpired(args[0],1)
    monkeypatch.setattr(subprocess,'run',timeout)
    with pytest.raises(ValueError,match='time'):process_runner.run_pdf_task('inspect','anything',1)
