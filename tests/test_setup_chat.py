import json
import httpx
import pytest
from fastapi.testclient import TestClient
from backend import assistant,store,config
from backend.app import app
from tests.conftest import sign_in
from tests.test_engine import fixture_pdf

def test_assistant(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    monkeypatch.setenv('OPENROUTER_API_KEY','mock-key')
    monkeypatch.setenv('OPENROUTER_MODEL','mock/model')
    config.values.cache_clear()
    requests=[]
    changes={'margin':3,'workflow':'saddle_two','orientation':'upright','center_cross':False}
    def mock(url,**kwargs):
        assert kwargs['headers']['Authorization']=='Bearer mock-key'
        requests.append(kwargs['json'])
        return httpx.Response(200,request=httpx.Request('POST',url),json={'choices':[{'message':{'content':json.dumps({'reply':'Tamam','changes':changes})}}]})
    monkeypatch.setattr(assistant.httpx,'post',mock)
    with TestClient(app) as c:
        sign_in(c)
        pdf=fixture_pdf(tmp_path/'source.pdf',n=12).read_bytes()
        p=c.post('/api/projects?filename=book.pdf',content=pdf).json()
        path='/api/projects/'+p['id']+'/chat'
        data=dict(name='Book',settings={**p['settings'],'language':'tr'},message='test')
        for i in range(6):
            data['message']=str(i)
            response=c.post(path,json=data)
            assert response.status_code==200,response.text
            settings=response.json()['settings']
            assert settings['margin']==3 and not settings['center_cross']
            assert settings['workflow']=='saddle_two'
            assert c.post(path[:-4]+'distances',json=settings).json()['selected']['nup']==4
            data['settings']=settings
        messages=requests[-1]['messages']
        assert 'Turkish' in messages[0]['content']
        assert len(messages)==10 and messages[1]['content']=='1'
        assert json.loads(messages[-1]['content'])['state']['geometry']['selected']['nup']==4
        assert [p['message'] for p in c.get(path).json()]==['2','3','4','5']
        for bad in [{'override_layout':True},{'rows':50,'workflow':'multi_up'},{'margin':'0'},{'api_key':'x'}]:
            changes=bad
            assert c.post(path,json=data).status_code==422
        assert len(c.get(path).json())==4
        c.delete('/api/projects/'+p['id'],headers={'Content-Length':'0'})
        assert assistant.history(p['id'])==[]

def test_position_edits():
    from tests.test_v02 import info,settings
    s=settings(orientation='auto')
    request=assistant.ChatRequest(name='Book',message='move',settings=s)
    g=assistant.geometry(info(),s)
    _,result=assistant.apply_changes(request,{'column_x':[6,141]},info(),g)
    assert result.row_y==g['selected']['row_y']
    assert result.orientation=='upright'
