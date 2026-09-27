import os
import pytest
from backend import config

@pytest.fixture(autouse=True)
def authentication_config(monkeypatch):
    for key,value in {'FOLIO_USERNAME':'admin','FOLIO_PASSWORD':'testing-password-only','FOLIO_SESSION_SECRET':'test-secret-'*5,'FOLIO_ORIGIN':'http://localhost','FOLIO_COOKIE_PATH':'/','FOLIO_ENV_FILE':os.devnull}.items():
        monkeypatch.setenv(key,value)
    config.values.cache_clear()
    yield
    config.values.cache_clear()

def sign_in(client):
    client.headers['X-Folio-Request']='1'
    response=client.post('/api/auth/login',json={'username':'admin','password':'testing-password-only'})
    assert response.status_code==200,response.text
    client.headers['X-CSRF-Token']=response.json()['csrf']
