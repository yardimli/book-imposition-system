"""Private configuration. Never expose dotenv values through API responses."""
import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]

@lru_cache(maxsize=1)
def values():
    path=Path(os.environ.get('FOLIO_ENV_FILE',str(ROOT/'.env')))
    return {**dotenv_values(path,interpolate=False),**os.environ}

def value(name,default=''):
    return values().get(name) or default

def origin():
    result=value('FOLIO_ORIGIN','http://localhost').rstrip('/')
    parsed=urlsplit(result)
    if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.path or parsed.query or parsed.fragment or parsed.username:
        raise ValueError('FOLIO_ORIGIN must be an origin without a path.')
    if parsed.scheme=='http' and parsed.hostname not in ('localhost','127.0.0.1','::1'):
        raise ValueError('HTTPS is required for remote access.')
    return result

def cookie_path():
    result=value('FOLIO_COOKIE_PATH','/book-imposition-system/')
    if not result.startswith('/') or not result.endswith('/') or any(ch in result for ch in '\r\n;'):
        raise ValueError('Invalid session cookie path.')
    return result

def ready():
    password=value('FOLIO_PASSWORD')
    secret=value('FOLIO_SESSION_SECRET')
    return 1<=len(value('FOLIO_USERNAME','admin'))<=64 and 12<=len(password)<=256 and len(secret)>=32 and password!='change-this-password'
