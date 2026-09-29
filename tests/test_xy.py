import pytest
import pikepdf
from backend.engine import Settings,recommend,make_plan,compose,inspect_pdf,PT,marks_commands
from tests.test_engine import fixture_pdf

def settings(h=195,**kw):
    return Settings(**(dict(schema_version=2,trim_w=135,trim_h=h,sheet_w=410 if h==195 else 440,sheet_h=285,orientation='rotated',grid_mode='manual',rows=2,cols=2,margin=0,crop_marks=False,crosses=False,gutter_x=10,gutter_y=2 if h==195 else 5)|kw))
def info(h=195):return dict(page_count=8,trim_w=135,trim_h=h,detected_bleed=0,available_bleed=0)

@pytest.mark.parametrize('h,x,y',[(195,[5,210],[6.5,143.5]),(210,[5,225],[5,145])])
def test_example_coordinates(h,x,y):
    c=recommend(info(h),settings(h))['selected']
    assert c['column_x']==pytest.approx(x)
    assert c['row_y']==pytest.approx(y)

@pytest.mark.parametrize('flip',['long','short'])
def test_custom_duplex_and_marks(flip):
    s=settings(column_x=[7,211],row_y=[7,145],flip=flip,crop_marks=True,marks_no_layout=True)
    p=make_plan(info(),s);c=p['selected']
    front,back=p['sides'][:2]
    assert front['slots'][0]['x']==7 and front['slots'][0]['y']==145
    for f,b in zip(front['slots'],back['slots']):
        assert b['x']==pytest.approx(s.sheet_w-f['x']-c['w'] if p['mirror_axis']=='x' else f['x'])
        assert b['y']==pytest.approx(s.sheet_h-f['y']-c['h'] if p['mirror_axis']=='y' else f['y'])
    mark=marks_commands(s,c,True)
    if p['mirror_axis']=='x':
        expected=(s.sheet_w-211-c['w'])*PT
        assert f'{expected:.6f} ' in mark
    else:
        expected=(s.sheet_h-145-c['h'])*PT
        assert f' {expected:.6f} ' in mark

def test_old_gutter_compatibility():
    s=settings(gutter=3,gutter_x=None,gutter_y=None)
    old=recommend(info(),s)['selected']
    new=recommend(info(),s.model_copy(update={'gutter_x':3,'gutter_y':3}))['selected']
    assert old==new

def test_custom_validation_and_override():
    s=settings(column_x=[5,190],row_y=[6.5,143.5])
    with pytest.raises(ValueError,match='POSITION_FIT'):recommend(info(),s)
    assert recommend(info(),s.model_copy(update={'override_layout':True}))['validation_warnings']==['POSITION_FIT']
    with pytest.raises(ValueError,match='POSITION_ORDER'):
        recommend(info(),settings(column_x=[210,5],row_y=[6.5,143.5],override_layout=True))
    with pytest.raises(ValueError,match='POSITION_SETTINGS'):
        recommend(info(),settings(column_x=[5],row_y=[6.5,143.5]))

def test_pdf_custom_placement(tmp_path):
    source=fixture_pdf(tmp_path/'source.pdf',n=8,w=135,h=195)
    data=inspect_pdf(source);s=settings(column_x=[7,211],row_y=[7,145])
    plan=make_plan(data,s);target=tmp_path/'imposed.pdf'
    compose(source,target,s,data,plan)
    with pikepdf.open(target) as pdf:
        assert len(pdf.pages)==2
        assert float(pdf.pages[0].mediabox[2])/PT==pytest.approx(410,abs=.001)
        commands=pdf.pages[0].Contents.read_bytes().decode()
        # A 90-degree page has its translation at the right edge of its placed footprint.
        slot=plan['sides'][0]['slots'][0]
        assert f"{(slot['x']+s.trim_h)*PT:.6f}" in commands
        assert f"{slot['y']*PT:.6f}" in commands
