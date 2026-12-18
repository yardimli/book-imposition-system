from __future__ import annotations
import json
import shutil
import uuid
import re
import hmac
import logging
import asyncio
import hashlib
from fastapi.exceptions import RequestValidationError
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from .filenames import normalize_filename_text
from . import store
from . import auth,config,assistant
from .process_runner import run_pdf_task
from .engine import Settings, inspect_pdf, recommend, make_plan, calibration_pdf, VERSION

@asynccontextmanager
async def lifespan(app):
    store.init()
    auth.init()
    config.origin();config.cookie_path()
    app.state.upload_lock=asyncio.Lock()
    yield

app=FastAPI(title='PrintReady Imposition Service',version=VERSION,lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.include_router(auth.router)

@app.middleware('http')
async def local_only(request,call_next):
    # The API is reachable only through the local gateway, but still authenticates EVERY client.
    if request.client and request.client.host not in ('127.0.0.1','::1','testclient'):
        return JSONResponse({'detail':'Direct remote API access is disabled.'},status_code=403)
    def reject(code,message):return JSONResponse({'detail':message},status_code=code,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    path=request.url.path
    mutating=request.method not in ('GET','HEAD')
    if request.method not in ('GET','HEAD','POST','PUT','DELETE'):return reject(405,'Method not allowed.')
    if request.headers.get('origin') and request.headers['origin']!=config.origin():return reject(403,'Request origin is not allowed.')
    if mutating:
        if request.headers.get('x-folio-request')!='1':return reject(403,'Missing request protection header.')
        limit=200*1024*1024 if path=='/api/projects' and request.method=='POST' else 65536
        length=request.headers.get('content-length','')
        if not length.isdigit():return reject(411,'Content-Length is required.')
        if int(length)>limit:return reject(413,'Request is too large.')
    if path not in ('/api/auth/session','/api/auth/login'):
        if not config.ready():return reject(503,'Authentication has not been configured.')
        current=await run_in_threadpool(auth.session,request)
        if not current:return reject(401,'Please sign in to continue.')
        if mutating and not hmac.compare_digest(request.headers.get('x-csrf-token','').encode(),current['csrf'].encode()):return reject(403,'Session verification failed. Reload and try again.')
    match=re.match(r'^/api/(?:projects|jobs)/([^/]+)',path)
    if match and not re.fullmatch(r'[a-f0-9]{32}',match[1]):return reject(404,'Not found.')
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['Content-Security-Policy']="default-src 'none'; frame-ancestors 'none'; sandbox"
    return response

@app.exception_handler(Exception)
async def unexpected_error(request,exc):
    logging.exception('Unhandled API error')
    return JSONResponse({'detail':'The request could not be completed. Check the private server log.'},status_code=500,headers={'Cache-Control':'no-store'})

@app.exception_handler(ValueError)
async def value_error(request,exc): return JSONResponse({'detail':str(exc)},status_code=422)

@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    return JSONResponse({'detail':'Invalid request. Check the entered values.'},status_code=422)

def get_project(id):
    p=store.project(id)
    if not p: raise HTTPException(404,'Project not found')
    return p

def get_job(id):
    j=store.job(id)
    if not j: raise HTTPException(404,'Job not found')
    return j

@app.get('/api/health')
def health(): return dict(status='ok',version=VERSION,pdfx_available=False,controller='Fiery',retention='until-project-deletion')

class TemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    settings: Settings

@app.get('/api/templates')
def templates():
    with store.connect() as db:
        return [store.decode(r) for r in db.execute('SELECT id,name,created,settings FROM templates ORDER BY created DESC')]

@app.post('/api/templates',status_code=201)
def create_template(value:TemplateCreate):
    name=value.name.strip()
    if not name or any(ord(c)<32 for c in name):raise HTTPException(422,'Enter a template name without control characters.')
    settings=value.settings.model_copy(update={'override_layout':False})
    id=uuid.uuid4().hex;created=store.now()
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM templates WHERE name_key=?',(name.casefold(),)).fetchone():
            raise HTTPException(409,'A template with this name already exists. Choose another name.')
        if db.execute('SELECT COUNT(*) FROM templates').fetchone()[0]>=200:
            raise HTTPException(409,'Template limit reached.')
        db.execute('INSERT INTO templates VALUES (?,?,?,?,?)',(id,name,name.casefold(),created,settings.model_dump_json()))
    return dict(id=id,name=name,created=created,settings=settings.model_dump())

class TemplateRename(BaseModel):
    name: str = Field(min_length=1, max_length=160)

@app.put('/api/templates/{id}')
def rename_template(id:str,value:TemplateRename):
    if not re.fullmatch(r'[a-f0-9]{32}',id):raise HTTPException(404,'Template not found.')
    name=value.name.strip()
    if not name or any(ord(c)<32 for c in name):raise HTTPException(422,'Enter a template name without control characters.')
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute('SELECT 1 FROM templates WHERE id=?',(id,)).fetchone():raise HTTPException(404,'Template not found.')
        if db.execute('SELECT 1 FROM templates WHERE name_key=? AND id<>?',(name.casefold(),id)).fetchone():
            raise HTTPException(409,'A template with this name already exists. Choose another name.')
        db.execute('UPDATE templates SET name=?,name_key=? WHERE id=?',(name,name.casefold(),id))
        result=store.decode(db.execute('SELECT id,name,created,settings FROM templates WHERE id=?',(id,)).fetchone())
    return result

@app.delete('/api/templates/{id}')
def delete_template(id:str):
    if not re.fullmatch(r'[a-f0-9]{32}',id):raise HTTPException(404,'Template not found.')
    with store.connect() as db:
        if not db.execute('DELETE FROM templates WHERE id=?',(id,)).rowcount:raise HTTPException(404,'Template not found.')
    return {'deleted':True}

def template_settings(id):
    if not re.fullmatch(r'[a-f0-9]{32}',id):raise HTTPException(404,'Template not found.')
    with store.connect() as db:
        row=db.execute('SELECT settings FROM templates WHERE id=?',(id,)).fetchone()
    if not row:raise HTTPException(404,'Template not found.')
    return Settings.model_validate_json(row['settings']).model_copy(update={'override_layout':False}).model_dump()

@app.get('/api/projects')
def projects():
    with store.connect() as db:
        return [store.decode(r) for r in db.execute('SELECT * FROM projects ORDER BY updated DESC')]

@app.post('/api/projects',status_code=201)
async def upload(request:Request,filename:str='interior.pdf',template_id:str|None=None):
    filename=normalize_filename_text(filename)
    preset=template_settings(template_id) if template_id else None
    if len(filename)>255 or any(ord(c)<32 for c in filename):raise HTTPException(422,'Invalid filename.')
    if not filename.lower().endswith('.pdf'): raise HTTPException(422,'Choose a PDF file.')
    if shutil.disk_usage(store.DATA).free<1024**3: raise HTTPException(507,'Less than 1 GB of free storage remains. Free space before uploading.')
    with store.connect() as db:
        if db.execute('SELECT COUNT(*) FROM projects').fetchone()[0]>=500:raise HTTPException(409,'Project limit reached. Delete unneeded projects before uploading.')
    lock=request.app.state.upload_lock
    if lock.locked():raise HTTPException(429,'Another PDF is being inspected. Try again shortly.')
    await lock.acquire()
    id=uuid.uuid4().hex; folder=store.DATA/id
    source=folder/'source.pdf'; size=0
    try:
        folder.mkdir()
        async with asyncio.timeout(120):
            with source.open('wb') as f:
                async for chunk in request.stream():
                    size+=len(chunk)
                    if size>200*1024*1024: raise HTTPException(413,'Maximum PDF size is 200 MB.')
                    f.write(chunk)
        with source.open('rb') as f:
            if b'%PDF-' not in f.read(1024): raise ValueError('This file is not a PDF.')
        info=await run_in_threadpool(run_pdf_task,'inspect',source)
        settings=Settings(schema_version=2,grid_mode='manual',marks_no_layout=True,center_cross=True,crop_marks=False,crosses=False,edge_bleed=True,repeat_back_page=min(2,info['page_count']),trim_w=info['trim_w'],trim_h=info['trim_h']).model_dump()
        if preset is not None:settings=preset
        name=Path(filename.replace('\\','/')).name[:160]
        with store.connect() as db:
            db.execute('INSERT INTO projects VALUES (?,?,?,?,?,?,?)',(id,Path(name).stem,name,store.now(),store.now(),json.dumps(info),json.dumps(settings)))
    except BaseException:
        if folder.resolve().parent==store.DATA and folder.exists():shutil.rmtree(folder)
        raise
    finally:lock.release()
    return get_project(id)

@app.get('/api/projects/{id}')
def read_project(id:str):
    p=get_project(id)
    inspection_for(p)
    return p

class ProjectUpdate(BaseModel):
    name:str=Field(min_length=1,max_length=160)
    settings:Settings

@app.put('/api/projects/{id}')
def update_project(id:str,value:ProjectUpdate):
    name=normalize_filename_text(value.name).strip() or 'Untitled'
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM projects WHERE id=?',(id,)).fetchone()
        if not row:raise HTTPException(404,'Project not found')
        current=store.decode(row)
        saved=Settings.model_validate(current['settings']).model_dump()
        if name!=current['name'] or value.settings.model_dump()!=saved:
            db.execute('UPDATE projects SET name=?,settings=?,updated=? WHERE id=?',(name,value.settings.model_dump_json(),store.now(),id))
    return get_project(id)

@app.delete('/api/projects/{id}')
def delete_project(id:str):
    get_project(id)
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        running=db.execute("SELECT id FROM jobs WHERE project_id=? AND status IN ('running','cancelling')",(id,)).fetchone()
        if running: raise HTTPException(409,'Cancel the running export and wait for the worker to stop before deleting.')
        # A cancelled worker may still hold files; Windows deletion will fail safely until released.
        folder=(store.DATA/id).resolve()
        if folder.parent!=store.DATA: raise HTTPException(400,'Invalid project path')
        if folder.exists():
            try: shutil.rmtree(folder)
            except OSError: raise HTTPException(409,'The worker is releasing project files. Try deletion again shortly.')
        db.execute('DELETE FROM projects WHERE id=?',(id,))
    return {'deleted':True}

def inspection_for(p):
    if 'edge_pages' not in p['inspection']:
        info=run_pdf_task('inspect',store.DATA/p['id']/'source.pdf')
        with store.connect() as db:db.execute('UPDATE projects SET inspection=? WHERE id=?',(json.dumps(info),p['id']))
        p['inspection']=info
    return p['inspection']

@app.get('/api/projects/{id}/chat')
def chat_history(id:str):
    get_project(id)
    return assistant.history(id)

@app.post('/api/projects/{id}/chat')
def chat(id:str,data:assistant.ChatRequest):
    return assistant.ask(id,data,inspection_for(get_project(id)))

@app.post('/api/projects/{id}/layout')
def layout(id:str,s:Settings): return recommend(inspection_for(get_project(id)),s)

@app.post('/api/projects/{id}/distances')
def distances(id:str,s:Settings):
    # Read-only diagnostic geometry, never persist export override settings.
    info=inspection_for(get_project(id))
    from .workflows import recommend_v2
    return recommend_v2(info,s.model_copy(update={'schema_version':2,'override_layout':True}))

@app.post('/api/projects/{id}/jobs',status_code=202)
def generate(id:str,s:Settings):
    p=get_project(id)
    if s.output!='standard': raise HTTPException(422,'PDF/X conversion and independent validation are not configured. Choose Original color PDF.')
    plan=make_plan(inspection_for(p),s)
    from .filenames import imposed_filename
    plan['download_filename']=imposed_filename(p['name'])
    plan['book_name']=p['name']
    if shutil.disk_usage(store.DATA).free<1024**3: raise HTTPException(507,'Less than 1 GB of free storage remains.')
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        active=db.execute("SELECT id FROM jobs WHERE project_id=? AND status IN ('queued','running','cancelling')",(id,)).fetchone()
        if active: return get_job(active['id'])
        if db.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running','cancelling')").fetchone()[0]>=20:
            raise HTTPException(429,'The export queue is full. Wait for existing jobs to finish.')
        jobid=uuid.uuid4().hex
        db.execute('INSERT INTO jobs (id,project_id,created,status,settings,plan) VALUES (?,?,?,?,?,?)',(jobid,id,store.now(),'queued',s.model_dump_json(),json.dumps(plan)))
    from .job_logs import event
    event(jobid,'info','Generation queued.')
    return get_job(jobid)

@app.get('/api/projects/{id}/jobs')
def list_jobs(id:str):
    get_project(id)
    with store.connect() as db:
        values=[store.decode(r) for r in db.execute('SELECT * FROM jobs WHERE project_id=? ORDER BY created DESC',(id,))]
    for j in values: j.pop('manifest',None)
    return values

@app.get('/api/jobs/{id}')
def read_job(id:str): return get_job(id)

@app.get('/api/jobs/{id}/logs')
def job_logs(id:str):
    job=get_job(id)
    from .job_logs import safe_message
    with store.connect() as db:
        entries=[dict(r) for r in db.execute('SELECT id,created,level,message FROM job_events WHERE job_id=? ORDER BY id',(id,))]
    for entry in entries:entry['message']=safe_message(entry['message'])
    return {'status':job['status'],'progress':job['progress'],'error':safe_message(job['error']) if job['error'] else None,'entries':entries}

@app.post('/api/jobs/{id}/cancel')
def cancel(id:str):
    get_job(id)
    with store.connect() as db:
        db.execute("UPDATE jobs SET status=CASE WHEN status='running' THEN 'cancelling' ELSE 'cancelled' END WHERE id=? AND status IN ('queued','running')",(id,))
    return get_job(id)

@app.get('/api/projects/{id}/source')
def source(id:str):
    p=get_project(id)
    return FileResponse(store.DATA/id/'source.pdf',media_type='application/pdf',filename=p['filename'])

@app.get('/api/projects/{id}/calibration')
def calibration(id:str):
    p=get_project(id);s=Settings(**p['settings']);token=hashlib.sha256(s.model_dump_json().encode()).hexdigest()[:24]
    target=store.DATA/id/f'calibration-{token}.pdf'
    if not target.exists():
        if len(list((store.DATA/id).glob('calibration-*.pdf')))>=32:raise HTTPException(409,'Calibration variant limit reached for this project.')
        temporary=target.with_suffix(f'.{uuid.uuid4().hex}.tmp')
        try:
            calibration_pdf(temporary,s);temporary.replace(target)
            target.with_suffix('.json').write_text(json.dumps({'settings':s.model_dump(),'created':store.now(),'engine':VERSION},indent=2),encoding='utf-8')
        finally:temporary.unlink(missing_ok=True)
    return FileResponse(target,media_type='application/pdf',filename=f'calibration-{s.sheet_w:g}x{s.sheet_h:g}mm.pdf')

@app.get('/api/jobs/{id}/file')
def output(id:str,inline:bool=False):
    j=get_job(id)
    if j['status']!='complete': raise HTTPException(409,'Export is not complete.')
    s=j['settings']; filename=j['plan'].get('download_filename') or f"interior-{s['sheet_w']:g}x{s['sheet_h']:g}mm-{id[:8]}.pdf"
    return FileResponse(store.DATA/j['project_id']/f'{id}.pdf',media_type='application/pdf',filename=filename,content_disposition_type='inline' if inline else 'attachment')

@app.get('/api/jobs/{id}/manifest')
def manifest(id:str):
    j=get_job(id)
    if j['status']!='complete': raise HTTPException(409,'Export is not complete.')
    return FileResponse(store.DATA/j['project_id']/f'{id}.json',media_type='application/json',filename=f'job-{id[:8]}.json')
