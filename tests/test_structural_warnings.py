import zlib
import pikepdf
import pytest
from fastapi.testclient import TestClient
from backend import store, worker
from backend.app import app
from backend.engine import Settings, compose, inspect_pdf, make_plan
from tests.conftest import sign_in
from tests.test_engine import fixture_pdf


def malformed_source(tmp_path):
    source=fixture_pdf(tmp_path/'source.pdf',n=2)
    with pikepdf.open(source) as pdf:
        compressor=zlib.compressobj()
        raw=compressor.compress(b'0 0 10 10 re f')+compressor.flush(zlib.Z_SYNC_FLUSH)
        form=pdf.make_stream(raw)
        form.Type=pikepdf.Name.XObject
        form.Subtype=pikepdf.Name.Form
        form.BBox=pikepdf.Array([0,0,100,100])
        form.Filter=pikepdf.Name.FlateDecode
        pdf.pages[0].obj.Resources.XObject=pikepdf.Dictionary(Bad=form)
        pdf.pages[0].obj.Contents=pdf.make_stream(b'q /Bad Do Q')
        target=tmp_path/'malformed.pdf'
        pdf.save(target)
    return target


def test_warning_export_download_and_reload(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    source=malformed_source(tmp_path)
    with pikepdf.open(source) as pdf:
        assert any('input stream is complete' in w for w in pdf.check_pdf_syntax())
    with TestClient(app) as client:
        sign_in(client)
        project=client.post('/api/projects',params={'filename':'book.pdf'},content=source.read_bytes()).json()
        job=client.post('/api/projects/'+project['id']+'/jobs',json=project['settings']).json()
        worker.execute_job(job['id'])
        saved=store.job(job['id'])
        assert saved['status']=='complete' and saved['progress']==100
        report=saved['report']
        assert report['geometry_verified'] and report['structural_warning_count']>0
        assert all(str(tmp_path) not in w for w in report['structural_warnings'])
        assert saved['manifest']['report']['structural_warnings']==report['structural_warnings']
        response=client.get('/api/jobs/'+job['id']+'/file')
        assert response.status_code==200 and response.content.startswith(b'%PDF')
        logs=client.get('/api/jobs/'+job['id']+'/logs').json()
        assert any(e['level']=='warning' and 'may be broken' in e['message'] for e in logs['entries'])
    with TestClient(app) as client:
        sign_in(client)
        assert client.get('/api/jobs/'+job['id']).json()['report']['structural_warnings']


def test_clean_output_has_no_warning(tmp_path):
    source=fixture_pdf(tmp_path/'source.pdf',n=2)
    settings=Settings()
    info=inspect_pdf(source)
    report=compose(source,tmp_path/'out.pdf',settings,info,make_plan(info,settings))
    assert report['structural_warnings']==[]
    assert report['structural_warning_count']==0


def test_geometry_failure_still_blocks(tmp_path,monkeypatch):
    source=fixture_pdf(tmp_path/'source.pdf',n=2)
    settings=Settings()
    info=inspect_pdf(source)
    original=pikepdf.Pdf.save
    def wrong_size(pdf,path,*args,**kwargs):
        pdf.pages[0].mediabox=pikepdf.Array([0,0,10,10])
        return original(pdf,path,*args,**kwargs)
    monkeypatch.setattr(pikepdf.Pdf,'save',wrong_size)
    target=tmp_path/'out.pdf'
    with pytest.raises(ValueError,match='sheet-size'):
        compose(source,target,settings,info,make_plan(info,settings))
    assert not target.exists()
    assert not target.with_suffix('.partial.pdf').exists()
