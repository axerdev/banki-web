"""Create an external configuration once. Existing files are never overwritten."""
import argparse
import os
from pathlib import Path
import re
import secrets

parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,default=Path('/etc/banki-web.env'))
args=parser.parse_args()
domain=input('Domain (https:// nélkül): ').strip().lower()
if len(domain)>253 or not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}',domain):
    raise SystemExit('Érvénytelen domain.')
admin='kezeles-'+secrets.token_hex(12)
content='\n'.join(['DEBUG=0','SECRET_KEY='+secrets.token_urlsafe(64),'ALLOWED_HOSTS='+domain,
    'CSRF_TRUSTED_ORIGINS=https://'+domain,'ADMIN_PATH='+admin,'TRUST_PROXY=1',''])
fd=os.open(args.output,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w',encoding='utf-8') as file:file.write(content)
print('Admin cím (őrizd meg): https://'+domain+'/'+admin+'/')
