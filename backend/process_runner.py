"""Keep native PDF parsing out of the web process and enforce wall-clock limits."""
import json
import os
import subprocess
import sys
from pathlib import Path
from . import store

def run_pdf_task(mode,argument,timeout=90):
    # Do not pass service password/secret environment variables into the native parser.
    environment={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','LANG','LC_ALL')}
    environment['FOLIO_DATA_DIR']=str(store.DATA)
    environment['FOLIO_ENV_FILE']=os.devnull
    environment['PYTHONDONTWRITEBYTECODE']='1'
    environment['PYTHONIOENCODING']='utf-8'
    flags={'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}
    try:
        result=subprocess.run([sys.executable,'-m','backend.pdf_process',mode,str(argument)],
            cwd=Path(__file__).resolve().parents[1],env=environment,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout,check=False,**flags)
    except subprocess.TimeoutExpired as exc:
        raise ValueError('PDF processing exceeded the time limit. Try a smaller or simplified PDF.') from exc
    if len(result.stdout)>8*1024*1024:raise ValueError('PDF processing returned an invalid response.')
    try:data=json.loads(result.stdout)
    except (ValueError,UnicodeDecodeError):raise ValueError('PDF processing stopped. The file may exceed the memory or complexity limit.')
    if result.returncode or not data.get('ok'):raise ValueError(data.get('detail','PDF processing failed.'))
    return data['result']
