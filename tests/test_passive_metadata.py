import pikepdf
import pytest
from backend.pdf_safety import inspect_passive_metadata

def document():
    pdf=pikepdf.Pdf.new();pdf.add_blank_page();return pdf

def test_view_allowed_but_script_blocked():
    pdf=document();pdf.Root.OpenAction=pikepdf.Array([None,pikepdf.Name.Fit])
    assert 'opening-view' in inspect_passive_metadata(pdf)[0]
    pdf.Root.OpenAction=pikepdf.Dictionary(S=pikepdf.Name.JavaScript,JS='test')
    with pytest.raises(ValueError):inspect_passive_metadata(pdf)

@pytest.mark.parametrize('subtype',['/application/x-c2pa-manifest-store','/application#2Fx-c2pa-manifest-store','/application/c2pa'])
def test_c2pa_only_and_nested_active_content_blocked(subtype):
    pdf=document();stream=pdf.make_stream(b'metadata');stream.Type=pikepdf.Name.EmbeddedFile
    stream.Subtype=pikepdf.Name(subtype)
    spec=pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Filespec,AFRelationship=pikepdf.Name('/C2PA_Manifest'),F='manifest.c2pa',EF=pikepdf.Dictionary(F=stream)))
    pdf.Root.AF=pikepdf.Array([spec])
    assert 'C2PA' in inspect_passive_metadata(pdf)[0]
    spec.JS='script'
    with pytest.raises(ValueError):inspect_passive_metadata(pdf)
    del spec.JS
    spec.AFRelationship=pikepdf.Name.Data
    with pytest.raises(ValueError):inspect_passive_metadata(pdf)

def test_other_embedded_files_blocked():
    pdf=document();stream=pdf.make_stream(b'other');stream.Type=pikepdf.Name.EmbeddedFile
    with pytest.raises(ValueError):inspect_passive_metadata(pdf)


def test_c2pa_upload_and_export_omits_attachment(tmp_path,monkeypatch):
    import io
    from fastapi.testclient import TestClient
    from backend import store,worker
    from backend.app import app
    from tests.conftest import sign_in
    from tests.test_engine import fixture_pdf
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    source=fixture_pdf(tmp_path/'source.pdf',n=4)
    with pikepdf.open(source) as pdf:
        stream=pdf.make_stream(b'provenance metadata')
        stream.Type=pikepdf.Name.EmbeddedFile
        stream.Subtype=pikepdf.Name('/application/c2pa')
        spec=pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Filespec,AFRelationship=pikepdf.Name('/C2PA_Manifest'),F='Content Credentials',EF=pikepdf.Dictionary(F=stream)))
        pdf.Root.AF=pikepdf.Array([spec])
        buf=io.BytesIO();pdf.save(buf)
    with TestClient(app) as client:
        sign_in(client)
        response=client.post('/api/projects?filename=c2pa.pdf',content=buf.getvalue(),headers={'Content-Type':'application/pdf'})
        assert response.status_code==201,response.text
        project=response.json()
        assert any('C2PA' in w for w in project['inspection']['warnings'])
        response=client.post(f"/api/projects/{project['id']}/jobs",json=project['settings'])
        assert response.status_code==202,response.text
        assert worker.run_once()
        job=client.get('/api/jobs/'+response.json()['id']).json()
        assert job['status']=='complete',job
        output=client.get('/api/jobs/'+job['id']+'/file')
        with pikepdf.open(io.BytesIO(output.content)) as pdf:
            assert '/AF' not in pdf.Root
            assert len(pdf.pages)>0
            assert not pdf.check_pdf_syntax()
            assert not any(isinstance(obj,(pikepdf.Dictionary,pikepdf.Stream)) and obj.get('/Type') in (pikepdf.Name.Filespec,pikepdf.Name.EmbeddedFile) for obj in pdf.objects)
