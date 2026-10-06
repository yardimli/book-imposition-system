import pytest
import pikepdf
from backend.engine import Settings, inspect_pdf, make_plan, compose, PT
from tests.test_engine import fixture_pdf

@pytest.mark.parametrize('rotation',[0,90,180,270])
def test_mixed_trim_keeps_artwork_and_centres_pages(tmp_path,rotation):
    source=fixture_pdf(tmp_path/'source.pdf',n=2,w=130,h=195,rotation=rotation)
    with pikepdf.open(source) as pdf:
        box=list(pdf.pages[1].mediabox)
        box[2]=float(box[2])+2*PT
        box[3]=float(box[3])+4*PT
        for key in ['MediaBox','TrimBox','BleedBox']:
            pdf.pages[1].obj['/'+key]=pikepdf.Array(box)
        mixed=tmp_path/'mixed.pdf';pdf.save(mixed)
    original=mixed.read_bytes()
    info=inspect_pdf(mixed)
    assert info['mixed_trim']
    assert any(w.startswith('MIXED_TRIM_ACCEPTED|') for w in info['warnings'])
    assert info['trim_w']==pytest.approx(134 if rotation in (90,270) else 132)
    assert info['trim_h']==pytest.approx(197 if rotation in (90,270) else 199)
    s=Settings(schema_version=2,trim_w=info['trim_w'],trim_h=info['trim_h'],sheet_w=300,sheet_h=450,grid_mode='manual',rows=2,cols=2,crop_marks=False,crosses=False)
    target=tmp_path/'out.pdf'
    report=compose(mixed,target,s,info,make_plan(info,s))
    assert report['mixed_trim'] and report['geometry_verified']
    with pikepdf.open(target) as pdf:
        form=next(page.obj.Resources.XObject['/P0'] for page in pdf.pages if '/P0' in page.obj.Resources.XObject)
        from backend.engine import page_geometry,matrix_for_page
        with pikepdf.open(mixed) as inp:
            g=page_geometry(inp.pages[0]);expected=matrix_for_page(g)
        expected[4]+=(info['trim_w']-g['width'])*PT/2
        expected[5]+=(info['trim_h']-g['height'])*PT/2
        assert list(map(float,form.Matrix))==pytest.approx(expected)
        assert not pdf.check_pdf_syntax()
    assert mixed.read_bytes()==original
