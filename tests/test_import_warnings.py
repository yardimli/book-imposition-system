import pytest
import pikepdf
from backend.engine import inspect_pdf,Settings,make_plan,compose
from tests.test_engine import fixture_pdf

def test_reversed_boxes_are_normalized(tmp_path):
    path=fixture_pdf(tmp_path/'normal.pdf',n=2)
    bad=tmp_path/'reversed.pdf'
    with pikepdf.open(path) as pdf:
        for page in pdf.pages:
            for key in ('/MediaBox','/CropBox','/TrimBox','/BleedBox'):
                x0,y0,x1,y1=page.mediabox
                page.obj[key]=pikepdf.Array([x1,y1,x0,y0])
        pdf.save(bad)
    original=bad.read_bytes();info=inspect_pdf(bad)
    assert info['trim_w']==pytest.approx(130,abs=.001)
    assert len(info['box_normalizations'])==2
    assert info['warnings'][0].startswith('BOX_NORMALIZED|2|1–2')
    s=Settings(schema_version=2,crop_marks=False,crosses=False)
    target=tmp_path/'out.pdf';compose(bad,target,s,info,make_plan(info,s))
    assert bad.read_bytes()==original
    with pikepdf.open(target) as pdf:assert not pdf.check_pdf_syntax()

@pytest.mark.parametrize('kind',['Link','Text','Highlight','Widget'])
def test_annotations_accepted_warned_and_omitted(tmp_path,kind):
    path=fixture_pdf(tmp_path/'normal.pdf',n=2);source=tmp_path/'annotated.pdf'
    with pikepdf.open(path) as pdf:
        a=pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Annot,Subtype=pikepdf.Name('/'+kind),Rect=pikepdf.Array([10,10,30,30])))
        pdf.pages[0].obj.Annots=pikepdf.Array([a])
        pdf.save(source)
    info=inspect_pdf(source)
    assert info['annotation_summary']['types']=={kind:1}
    assert any(w.startswith('ANNOTATIONS_OMITTED|1|1|') for w in info['warnings'])
    s=Settings(schema_version=2,crop_marks=False,crosses=False)
    target=tmp_path/'out.pdf';compose(source,target,s,info,make_plan(info,s))
    with pikepdf.open(target) as pdf:
        assert all(not p.obj.get('/Annots') for p in pdf.pages)
        assert '/AcroForm' not in pdf.Root

def test_real_overflow_still_rejected(tmp_path):
    source=fixture_pdf(tmp_path/'normal.pdf',n=1);bad=tmp_path/'bad.pdf'
    with pikepdf.open(source) as pdf:
        pdf.pages[0].trimbox=pikepdf.Array([-10,0,100,100]);pdf.save(bad)
    with pytest.raises(ValueError,match='Page 1: TrimBox'):inspect_pdf(bad)
