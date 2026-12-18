from __future__ import annotations
import json
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from . import config
from .filenames import normalize_filename_text

# Never place private PDF files in Apache's document root.
DATA = Path(config.value('FOLIO_DATA_DIR') or Path.home()/'.local'/'share'/'folio-imposition').resolve()

def now(): return datetime.now(timezone.utc).isoformat()

def connect():
    DATA.mkdir(parents=True,exist_ok=True)
    if os.name=='posix': DATA.chmod(0o700)
    db=sqlite3.connect(DATA/'folio.sqlite3',timeout=30)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def init():
    with connect() as db:
        db.execute('PRAGMA journal_mode=WAL')
        db.executescript('''
        CREATE TABLE IF NOT EXISTS templates (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE,
            created TEXT NOT NULL, settings TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, filename TEXT NOT NULL,
            created TEXT NOT NULL, updated TEXT NOT NULL, inspection TEXT NOT NULL, settings TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS chat (
            id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            message TEXT NOT NULL, reply TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS chat_project ON chat(project_id,id);
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            created TEXT NOT NULL, status TEXT NOT NULL, progress INTEGER NOT NULL DEFAULT 0,
            settings TEXT NOT NULL, plan TEXT NOT NULL, error TEXT, report TEXT, manifest TEXT);
        CREATE TABLE IF NOT EXISTS job_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
            created TEXT NOT NULL, level TEXT NOT NULL, message TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS job_events_job ON job_events(job_id,id);
        ''')

def decode(row):
    if row is None: return None
    value=dict(row)
    if 'filename' in value:
        value['filename']=normalize_filename_text(value['filename'])
        value['name']=normalize_filename_text(value['name'])
    for key in ('inspection','settings','plan','report','manifest'):
        if key in value and value[key] is not None: value[key]=json.loads(value[key])
    return value

def project(id):
    with connect() as db: return decode(db.execute('SELECT * FROM projects WHERE id=?',(id,)).fetchone())

def job(id):
    with connect() as db: return decode(db.execute('SELECT * FROM jobs WHERE id=?',(id,)).fetchone())
