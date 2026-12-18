import json
import pytest
from reportlab.pdfgen.canvas import Canvas
from backend.alignment import sample,analyze,measure
from backend.engine import PT,Settings,inspect_pdf,make_plan
from backend import assistant,store

@pytest.mark.parametrize('orientation',['rotated','upright'])
@pytest.mark.parametrize('flip',['short','long'])
def test_duplex_alignment(tmp_path,orientation,flip):
    path=tmp_path/'source.pdf'
    pdf=Canvas(str(path),pagesize=(130*PT,195*PT))
    for i in range(12):
        pdf.setFont('Courier',10)
        for j in range(24):
            pdf.drawString(15*PT,(165-j*5+2*(i%2))*PT,'Body text measured across many repeated lines')
        pdf.drawString(12,8,str(i+1))
        pdf.showPage()
    pdf.save()
    s=Settings(schema_version=2,sheet_w=460,sheet_h=460,workflow='multi_up',orientation=orientation,
               flip=flip,offset_x=1,offset_y=1,grid_mode='manual',rows=2,cols=2)
    info=inspect_pdf(path)
    p=make_plan(info,s)
    pairs=sample(p)
    boxes=measure(path,info,pairs)
    assert len(pairs)==6 and measure(path,info,pairs)==boxes
    result=analyze(p,s,pairs,boxes)
    assert result['status']=='consistent'
    fix=result['recommended_absolute_mm']
    if orientation=='upright':assert fix['offset_y']==pytest.approx(-2 if flip=='long' else 2)
    else:assert fix['offset_x']==pytest.approx(2 if flip=='long' else -2)
    updated=s.model_copy(update=fix)
    plan=make_plan(info,updated)
    result=analyze(plan,updated,sample(plan),boxes)
    assert abs(result['examples'][0]['dy'])<=.01
    assert abs(result['examples'][0]['dx'])<=.01
    assert analyze(p,s,pairs,{})['status']=='insufficient'
    for i in (1,3,5):
        boxes[str(i)][1]+=5
        boxes[str(i)][3]+=5
    assert analyze(p,s,pairs,boxes)['status']=='variable'

def test_vision_is_opt_in(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path)
    store.init()
    with store.connect() as db:
        db.execute("INSERT INTO projects VALUES ('test','test','test','now','now','{}','{}')")
    from tests.test_v02 import info,settings
    import httpx
    monkeypatch.setattr(assistant.config,'value',lambda name:'mock')
    calls=[]
    def post(url,**kw):
        calls.append(kw['json']['messages'][-1]['content'])
        answer={'reply':'No text','align_text':True,'changes':{'offset_x':6}}
        return httpx.Response(200,request=httpx.Request('POST',url),json={'choices':[{'message':{'content':json.dumps(answer)}}]})
    def task(mode,payload,timeout):
        if 'sheet' in json.loads(payload):return ['a','b','c','d']
        return dict(sheet=1,measured=0,sampled=4,status='insufficient')
    monkeypatch.setattr(assistant.httpx,'post',post)
    monkeypatch.setattr(assistant,'run_pdf_task',task)
    for vision in (False,True):
        data=assistant.ChatRequest(name='Book',message='Align front and back',settings=settings(),vision=vision)
        result=assistant.ask('test',data,info())
        assert result['settings']['offset_x']==0 and result['overlay']=='c'
    assert isinstance(calls[0],str)
    assert len(calls[1])==5
