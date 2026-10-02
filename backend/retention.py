"""Keep the latest usable output plus any current attempt, never the source PDF."""
import logging
import re
from . import store


def prune_project(project_id):
    if not re.fullmatch(r'[a-f0-9]{32}',project_id):raise ValueError('Invalid project ID')
    directory=(store.DATA/project_id).resolve()
    if directory.parent!=store.DATA.resolve():raise ValueError('Invalid project directory')
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        rows=db.execute('SELECT id,status FROM jobs WHERE project_id=? ORDER BY created DESC,rowid DESC',(project_id,)).fetchall()
        latest_complete=next((r['id'] for r in rows if r['status']=='complete'),None)
        keep={latest_complete,rows[0]['id'] if rows else None}
        for row in rows:
            if row['status'] in ('queued','running','cancelling'):continue
            if row['id']==latest_complete:continue
            if not re.fullmatch(r'[a-f0-9]{32}',row['id']):continue
            try:
                for suffix in ('.pdf','.json','.partial.pdf'):
                    target=directory/(row['id']+suffix)
                    if target.resolve().parent!=directory:raise ValueError('Invalid export path')
                    target.unlink(missing_ok=True)
            except OSError:
                logging.exception('Could not remove obsolete export %s; will retry',row['id'])
                continue
            if row['id'] not in keep:db.execute('DELETE FROM jobs WHERE id=?',(row['id'],))


def prune_all():
    with store.connect() as db: ids=[r['id'] for r in db.execute('SELECT id FROM projects')]
    for id in ids:prune_project(id)
