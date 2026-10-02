"""Bounded, authenticated job diagnostics, separate from private server logs."""
import logging
import re
import traceback
from pathlib import Path
from . import store,config


def safe_message(message):
    text=str(message)
    for key in ('FOLIO_PASSWORD','FOLIO_SESSION_SECRET'):
        secret=config.value(key)
        if secret:text=text.replace(secret,'[redacted]')
    for path in (str(store.DATA),str(config.ROOT)):
        text=text.replace(path,'[private path]').replace(path.replace('\\','/'),'[private path]')
    text=re.sub(r"(?i)(password|secret|token|authorization|cookie)\s*[:=]\s*[^\s,;]+",r'\1=[redacted]',text)
    text=re.sub(r"(?i)(?:[a-z]:[\\/]|/)[^\s\"'<>]+",'[path]',text)
    text=''.join(c for c in text if c in '\n\t' or ord(c)>=32)
    return text[:6000]


def event(job_id,level,message):
    try:
        with store.connect() as db:
            if not db.execute('SELECT 1 FROM jobs WHERE id=?',(job_id,)).fetchone():return
            db.execute('INSERT INTO job_events(job_id,created,level,message) VALUES (?,?,?,?)',(job_id,store.now(),level,safe_message(message)))
            db.execute('DELETE FROM job_events WHERE job_id=? AND id NOT IN (SELECT id FROM job_events WHERE job_id=? ORDER BY id DESC LIMIT 100)',(job_id,job_id))
    except Exception:logging.exception('Could not record job diagnostic')


def failure(job_id,stage,exc):
    lines=[stage+': '+type(exc).__name__+': '+str(exc)]
    for frame in traceback.extract_tb(exc.__traceback__)[-12:]:
        lines.append(f'  {Path(frame.filename).name}:{frame.lineno} in {frame.name}')
    event(job_id,'error','\n'.join(lines))
