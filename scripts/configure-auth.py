"""Create private credentials once. Never print passwords or overwrite existing settings."""
import argparse
import os
import secrets
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--origin',default='https://thelastparagraph.com')
p.add_argument('--file',default=str(Path(__file__).resolve().parents[1]/'.env'))
args=p.parse_args()
if any(c in args.origin for c in "'\r\n"):
    p.error('Invalid origin')
target=Path(args.file)
content=f"FOLIO_USERNAME='admin'\nFOLIO_PASSWORD='{secrets.token_urlsafe(24)}'\nFOLIO_SESSION_SECRET='{secrets.token_urlsafe(48)}'\nFOLIO_ORIGIN='{args.origin}'\nFOLIO_COOKIE_PATH='/book-imposition-system/'\n"
try:
    descriptor=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
except FileExistsError:
    p.exit(message='Existing .env preserved. Edit it to change the password.\n')
with os.fdopen(descriptor,'w',encoding='utf-8') as stream:stream.write(content)
print('Private .env created. Open it locally to retrieve or change your password. Restart the API after changes.')
