"""Single-workspace authentication: opaque revocable sessions and CSRF tokens."""
import json
import hashlib
import hmac
import secrets
import time
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, SecretStr
from . import config,store

router=APIRouter(prefix='/api/auth')
COOKIE='folio_session'
SESSION_SECONDS=8*60*60
IDLE_SECONDS=30*60

def sha(value):return hashlib.sha256(value.encode('utf-8')).hexdigest()
def epoch():return hmac.new(config.value('FOLIO_SESSION_SECRET').encode(),json.dumps([config.value('FOLIO_USERNAME','admin'),config.value('FOLIO_PASSWORD')]).encode(),hashlib.sha256).hexdigest()
def csrf(token):return hmac.new(config.value('FOLIO_SESSION_SECRET').encode(),('csrf:'+token).encode(),hashlib.sha256).hexdigest()

def init():
    with store.connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, epoch TEXT NOT NULL, expires REAL NOT NULL, seen REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS login_attempts(client TEXT NOT NULL, created REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS login_attempt_time ON login_attempts(created);
        ''')

def session(request):
    token=request.cookies.get(COOKIE,'')
    if not 40<=len(token)<=100 or not config.ready():return None
    stamp=time.time()
    with store.connect() as db:
        row=db.execute('SELECT * FROM sessions WHERE token_hash=?',(sha(token),)).fetchone()
        if not row or row['expires']<=stamp or row['seen']<=stamp-IDLE_SECONDS or not hmac.compare_digest(row['epoch'],epoch()):return None
        db.execute('UPDATE sessions SET seen=? WHERE token_hash=?',(stamp,sha(token)))
    return {'csrf':csrf(token),'expires':row['expires']}

@router.get('/session')
def status(request:Request):
    current=session(request)
    return {'configured':config.ready(),'authenticated':bool(current),**(current or {})}

class Login(BaseModel):
    username:str=Field(min_length=1,max_length=64)
    password:SecretStr=Field(min_length=1,max_length=256)

@router.post('/login')
def login(request:Request,body:Login):
    if not config.ready():raise HTTPException(503,'Set a password and session secret in the private .env file, then restart the service.')
    # Gateway overwrites this value from REMOTE_ADDR; direct callers cannot evade the global cap.
    client=sha(request.headers.get('x-folio-client-ip',request.client.host if request.client else 'unknown')[:64])
    stamp=time.time()
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('DELETE FROM login_attempts WHERE created<?',(stamp-900,))
        total=db.execute('SELECT COUNT(*) FROM login_attempts').fetchone()[0]
        attempts=db.execute('SELECT COUNT(*) FROM login_attempts WHERE client=?',(client,)).fetchone()[0]
        if total>=60 or attempts>=10:raise HTTPException(429,'Too many login attempts. Try again in 15 minutes.',headers={'Retry-After':'900'})
        db.execute('INSERT INTO login_attempts VALUES (?,?)',(client,stamp))
    expected=hashlib.pbkdf2_hmac('sha256',config.value('FOLIO_PASSWORD').encode(),config.value('FOLIO_SESSION_SECRET').encode(),600000)
    submitted=hashlib.pbkdf2_hmac('sha256',body.password.get_secret_value().encode(),config.value('FOLIO_SESSION_SECRET').encode(),600000)
    password_matches=hmac.compare_digest(expected,submitted)
    username_matches=hmac.compare_digest(body.username.encode(),config.value('FOLIO_USERNAME','admin').encode())
    if not (password_matches and username_matches):raise HTTPException(401,'Incorrect username or password.')
    token=secrets.token_urlsafe(32)
    with store.connect() as db:
        db.execute('DELETE FROM sessions WHERE expires<? OR seen<?',(stamp,stamp-IDLE_SECONDS))
        db.execute('DELETE FROM sessions WHERE token_hash=?',(sha(request.cookies.get(COOKIE,'')),))
        # Bound the session table, including repeated successful logins.
        db.execute('DELETE FROM sessions WHERE token_hash IN (SELECT token_hash FROM sessions ORDER BY seen DESC LIMIT -1 OFFSET 39)')
        db.execute('INSERT INTO sessions VALUES (?,?,?,?)',(sha(token),epoch(),stamp+SESSION_SECONDS,stamp))
    response=JSONResponse({'authenticated':True,'csrf':csrf(token),'expires':stamp+SESSION_SECONDS})
    response.set_cookie(COOKIE,token,max_age=SESSION_SECONDS,path=config.cookie_path(),secure=config.origin().startswith('https:'),httponly=True,samesite='strict')
    return response

@router.post('/logout')
def logout(request:Request):
    with store.connect() as db:db.execute('DELETE FROM sessions WHERE token_hash=?',(sha(request.cookies.get(COOKIE,'')),))
    response=JSONResponse({'authenticated':False})
    response.delete_cookie(COOKIE,path=config.cookie_path(),secure=config.origin().startswith('https:'),httponly=True,samesite='strict')
    return response
