"""One durable SQLite-backed worker. Start one worker process per installation."""
import json
import logging
import platform
import time
from importlib.metadata import version
from . import store
from .job_logs import event,failure
from .retention import prune_project,prune_all
from .engine import Settings, compose, VERSION

def run_once():
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY created LIMIT 1").fetchone()
        if row is None: return False
        job=store.decode(row)
        db.execute("UPDATE jobs SET status='running',progress=5 WHERE id=?",(job['id'],))
    event(job['id'],'info','Worker started. PDF process time limit: 180 seconds.')
    from .process_runner import run_pdf_task
    try:
        run_pdf_task('compose',job['id'],timeout=180)
    except Exception as exc:
        failure(job['id'],'PDF process stopped',exc)
        logging.exception('Bounded PDF task failed')
        with store.connect() as db:
            db.execute("UPDATE jobs SET status=CASE WHEN status='cancelling' THEN 'cancelled' ELSE 'failed' END,error='PDF processing exceeded its resource limit or could not complete.' WHERE id=? AND status IN ('running','cancelling')",(job['id'],))
        directory=store.DATA/job['project_id']
        (directory/f"{job['id']}.partial.pdf").unlink(missing_ok=True)
    return True

def execute_job(id):
    job=store.job(id)
    if not job:return
    project=store.project(job['project_id'])
    if not project:return
    directory=store.DATA/project['id']
    def cancelled():
        current=store.job(id)
        return current is None or current['status'] in ('cancelled','cancelling')
    def progress(value):
        with store.connect() as db: db.execute("UPDATE jobs SET progress=? WHERE id=? AND status='running'",(value,id))
    try:
        event(id,'info',f"Composing PDF: {project['inspection']['page_count']} source pages; {job['settings']['sheet_w']} x {job['settings']['sheet_h']} mm sheet.")
        output=directory/f'{id}.pdf'
        report=compose(directory/'source.pdf',output,Settings(**job['settings']),project['inspection'],job['plan'],cancelled,progress)
        if report.get('structural_warnings'):
            event(id,'warning','PDF generated with structural warnings. The result may be broken or print incorrectly. Review every page and print a proof before production. Open Job log for details.')
            for diagnostic in report['structural_warnings'][:20]:
                event(id,'warning',diagnostic)
            if len(report['structural_warnings'])>20:
                event(id,'warning','Additional structural warnings are recorded in the job manifest.')
        event(id,'info','PDF composition finished. Writing reproducibility manifest.')
        manifest=dict(engine=VERSION,python=platform.python_version(),pikepdf=version('pikepdf'),
            source_sha256=project['inspection']['sha256'],source_filename=project['filename'],created=job['created'],
            download_filename=job['plan'].get('download_filename'),book_name=job['plan'].get('book_name'),controller='Fiery — exact version not yet verified',settings=job['settings'],plan=job['plan'],report=report)
        manifest_path=directory/f'{id}.json'
        manifest_path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        with store.connect() as db:
            if cancelled():
                output.unlink(missing_ok=True); manifest_path.unlink(missing_ok=True)
                db.execute("UPDATE jobs SET status='cancelled' WHERE id=?",(id,))
            else: db.execute("UPDATE jobs SET status='complete',progress=100,report=?,manifest=? WHERE id=?",(json.dumps(report),json.dumps(manifest),id))
        event(id,'info','Job '+store.job(id)['status']+'.')
    except InterruptedError:
        event(id,'warning','Generation cancelled; previous completed PDF is preserved.')
        with store.connect() as db: db.execute("UPDATE jobs SET status='cancelled' WHERE id=?",(id,))
    except Exception as exc:
        failure(id,'PDF generation failed',exc)
        logging.exception('Job %s failed',id)
        with store.connect() as db: db.execute("UPDATE jobs SET status='failed',error=? WHERE id=?",('PDF processing failed. Open Job log for details.',id))
    try:prune_project(job['project_id'])
    except Exception:logging.exception('Export retention cleanup failed')

def main():
    store.init()
    with store.connect() as db:
        db.execute("UPDATE jobs SET status='failed',error='Worker restarted during processing. Generate again to retry.' WHERE status='running'")
        db.execute("UPDATE jobs SET status='cancelled' WHERE status='cancelling'")
    next_cleanup=0
    while True:
        if time.monotonic()>=next_cleanup:
            try:prune_all()
            except Exception:logging.exception('Export retention cleanup failed')
            next_cleanup=time.monotonic()+60
        if not run_once(): time.sleep(.5)

if __name__=='__main__': main()
