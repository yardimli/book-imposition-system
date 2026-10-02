import json
import unicodedata
from backend.filenames import normalize_filename_text, imposed_filename
from backend import store


def test_dos_decoded_combining_accents():
    damaged='dizgi, senol durmus, dilenciler ko╠êyu╠ê'
    assert normalize_filename_text(damaged)=='dizgi, senol durmus, dilenciler köyü'
    assert imposed_filename(damaged).endswith('köyü_BookCoverZone_IMPOSITION.pdf')


def test_valid_names_and_literal_symbols_are_preserved():
    for name in ['Şenol Durmuş, Dilenciler Köyü.pdf','中文 Ελληνικά.pdf','box ╠ê diagram.pdf']:
        assert normalize_filename_text(name)==name
    decomposed=unicodedata.normalize('NFD','köyü.pdf')
    assert normalize_filename_text(decomposed)=='köyü.pdf'
    assert normalize_filename_text(normalize_filename_text(decomposed))=='köyü.pdf'


def test_legacy_project_read_leaves_storage_unchanged(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    store.init()
    name='ko╠êyu╠ê'
    with store.connect() as db:
        db.execute('INSERT INTO projects VALUES (?,?,?,?,?,?,?)',('a'*32,name,name+'.pdf',store.now(),store.now(),json.dumps({}),json.dumps({})))
    project=store.project('a'*32)
    assert project['name']=='köyü' and project['filename']=='köyü.pdf'
    assert project['id']=='a'*32
    with store.connect() as db:
        assert db.execute('SELECT name FROM projects').fetchone()['name']==name

def test_upload_name_round_trip(tmp_path,monkeypatch):
    from fastapi.testclient import TestClient
    from backend.app import app
    from tests.conftest import sign_in
    from tests.test_engine import fixture_pdf
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    source=fixture_pdf(tmp_path/'book.pdf',n=1)
    with TestClient(app) as client:
        sign_in(client)
        response=client.post('/api/projects',params={'filename':'dilenciler ko╠êyu╠ê.pdf'},content=source.read_bytes())
        assert response.status_code==201,response.text
        project=response.json()
        assert project['name']=='dilenciler köyü'
        assert project['filename']=='dilenciler köyü.pdf'
        assert client.get('/api/projects').json()[0]['name']==project['name']
        download=client.get('/api/projects/'+project['id']+'/source')
        assert download.content==source.read_bytes()
        assert '%C3%B6' in download.headers['content-disposition']
