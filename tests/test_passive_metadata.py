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

@pytest.mark.parametrize('subtype',['/application/x-c2pa-manifest-store','/application#2Fx-c2pa-manifest-store'])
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
