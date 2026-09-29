import pytest
import pikepdf
from backend.engine import Settings,make_plan,compose,inspect_pdf
from tests.test_engine import fixture_pdf

def config(**kw):
    return Settings(**(dict(schema_version=2,workflow='saddle',saddle_manual_grid=True,grid_mode='manual',rows=2,cols=1,orientation='rotated',sheet_w=285,sheet_h=410,margin=0,crop_marks=False,crosses=False)|kw))
def info(n=24):return dict(page_count=n,trim_w=130,trim_h=195,available_bleed=0,detected_bleed=0)

@pytest.mark.parametrize('rotation',[0,90])
@pytest.mark.parametrize('flip',['long','short'])
def test_standard_pairs_both_layouts(rotation,flip):
    s=config(rows=2 if rotation else 1,cols=1 if rotation else 2,orientation='rotated' if rotation else 'upright',flip=flip)
    p=make_plan(info(),s);c=p['selected']
    assert c['rows']==s.rows and c['cols']==s.cols
    # Front physical cells are paired with their correctly reflected backs.
    for front,back in zip(p['sides'][::2],p['sides'][1::2]):
        assert sum(x['page']+1 for x in front['slots'])==25
        for f,b in zip(front['slots'],back['slots']):
            number=f['page']+1
            assert b['page']+1==(number+1 if number%2 else number-1)
            assert b['x']==pytest.approx(s.sheet_w-f['x']-c['w'] if p['mirror_axis']=='x' else f['x'])
            assert b['y']==pytest.approx(s.sheet_h-f['y']-c['h'] if p['mirror_axis']=='y' else f['y'])
    if not rotation and flip=='long':
        assert [v['page']+1 for v in sorted(p['sides'][0]['slots'],key=lambda v:v['x'])]==[24,1]
        assert [v['page']+1 for v in sorted(p['sides'][1]['slots'],key=lambda v:v['x'])]==[2,23]

def test_rotated_fold_bleed_and_export(tmp_path):
    source=fixture_pdf(tmp_path/'book.pdf',n=24,bleed=3)
    i=inspect_pdf(source);s=config(edge_bleed=True,crop_marks=True,marks_no_layout=True)
    p=make_plan(i,s)
    assert p['selected']['rows']==2 and p['selected']['cols']==1
    assert [v['page']+1 for v in p['sides'][0]['slots']]==[1,24]
    assert p['page_bleeds'][0][0]==0
    assert p['page_bleeds'][23][2]==0
    target=tmp_path/'booklet.pdf';compose(source,target,s,i,p)
    with pikepdf.open(target) as pdf:
        assert len(pdf.pages)==12
        assert len(pdf.pages[0].Resources.XObject)==2

def test_saddle_rejects_arbitrary_grid_even_with_override():
    with pytest.raises(ValueError,match='SADDLE_GRID'):make_plan(info(),config(cols=2,override_layout=True))
    with pytest.raises(ValueError,match='SADDLE_ORIENTATION'):make_plan(info(),config(orientation='upright'))
