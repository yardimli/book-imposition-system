"""Bounded child-process entry point. Arguments are internal IDs/paths, never shell code."""
import json
import os
import sys

def limits():
    if os.name=='posix':
        import resource
        resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
        resource.setrlimit(resource.RLIMIT_CPU,(120,125))
        resource.setrlimit(resource.RLIMIT_FSIZE,(2*1024**3,2*1024**3))
        resource.setrlimit(resource.RLIMIT_NOFILE,(128,128))

def main():
    limits()
    from pathlib import Path
    from .engine import inspect_pdf
    mode=sys.argv[1]
    try:
        if mode=='inspect':
            result=inspect_pdf(Path(sys.argv[2]))
        elif mode=='alignment':
            from .alignment import run
            result=run(sys.argv[2])
        elif mode=='compose':
            from .worker import execute_job
            execute_job(sys.argv[2]);result={'ok':True}
        else: raise ValueError('Unknown task')
        print(json.dumps({'ok':True,'result':result}))
    except ValueError as exc:
        print(json.dumps({'ok':False,'detail':str(exc)[:500]}));sys.exit(2)
    except Exception:
        print(json.dumps({'ok':False,'detail':'The PDF could not be processed safely.'}));sys.exit(2)

if __name__=='__main__':main()
