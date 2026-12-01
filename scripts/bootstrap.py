"""Első indítás: függőségek, adatbázis, biztonságos saját adminfiók."""
import sys
if hasattr(sys.stdout,'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent
os.chdir(ROOT)
def run(*args): subprocess.run([sys.executable,*args],check=True)

requirements_file='requirements.lock.txt' if (ROOT/'requirements.lock.txt').exists() else 'requirements.txt'
requirements=(ROOT/requirements_file).read_bytes()
stamp=ROOT/'.venv'/'requirements.sha256'
digest=hashlib.sha256(requirements).hexdigest()
if not stamp.exists() or stamp.read_text()!=digest:
    run('-m','pip','install','-r',requirements_file)
    stamp.parent.mkdir(exist_ok=True)
    stamp.write_text(digest)
run('scripts/setup_assets.py')
run('manage.py','migrate','--noinput')
if '--demo' in sys.argv:
    run('manage.py','seed_content','--demo-base')
    run('manage.py','seed_demo')
else:
    run('manage.py','seed_content')
sys.path.insert(0,str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from django.conf import settings
if not get_user_model().objects.filter(is_superuser=True).exists():
    print('\nHozz létre saját adminfiókot! A jelszó begépeléskor nem látszik.\n')
    run('manage.py','createsuperuser')
print('\nWeboldal: http://127.0.0.1:8000/')
print(f'Admin: http://127.0.0.1:8000/{settings.ADMIN_PATH}/')
print('Leállítás: Ctrl+C\n')
