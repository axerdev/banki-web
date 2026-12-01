#!/usr/bin/env python3
"""Run with the web app's virtualenv Python; no API token required.

    workon banki-env
    python scripts/update_pythonanywhere.py
    python scripts/update_pythonanywhere.py --wsgi /var/www/YOUR_WSGI_FILE.py

Pause admin edits/uploads during deployment. Backups include the SQLite database
and uploads, but not .env. On failure, do not reload until the issue is resolved.
"""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parent.parent


def run(args, capture=False):
    return subprocess.run(
        args, cwd=ROOT, check=True, text=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE if capture else None, timeout=1800,
        env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'PIP_NO_INPUT': '1'},
    )


def update(wsgi=None):
    if wsgi is not None:
        wsgi = Path(wsgi).resolve(strict=True)
        if not wsgi.is_file() or not os.access(wsgi, os.W_OK):
            raise RuntimeError('A WSGI-fájl nem írható. Ellenőrizd a Web oldalon látható útvonalat.')
    if run(['git', 'status', '--porcelain'], True).stdout.strip():
        raise RuntimeError('Helyi módosítások vannak. Előbb commitold vagy rendezd őket; a script nem törli őket.')
    run(['git', 'symbolic-ref', '--quiet', 'HEAD'], True)
    run(['git', 'rev-parse', '--abbrev-ref', '@{upstream}'], True)
    previous = run(['git', 'rev-parse', 'HEAD'], True).stdout.strip()
    print(f'Jelenlegi commit: {previous}', flush=True)

    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    backup = ROOT / 'backups' / f'pythonanywhere-{stamp}-{uuid.uuid4().hex[:8]}.tar.gz'
    print('Adatbázis és feltöltések mentése…', flush=True)
    run([sys.executable, 'manage.py', 'backup_site', str(backup)])
    print(f'Mentés: {backup}', flush=True)

    print('Frissítés az aktuális ág követett GitHub-ágáról…', flush=True)
    run(['git', 'pull', '--ff-only'])
    run([sys.executable, '-m', 'pip', 'install', '--no-cache-dir', '-r', 'requirements.lock.txt'])
    run([sys.executable, 'manage.py', 'check'])
    run([sys.executable, 'manage.py', 'migrate', '--noinput'])
    run([sys.executable, 'manage.py', 'collectstatic', '--noinput'])
    if wsgi is not None:
        # PythonAnywhere documents touching its WSGI file as a reload trigger.
        # Never create a missing file, and never change its contents.
        os.utime(wsgi, None)
        print('Frissítés kész; az újratöltési jelzés elküldve. Ellenőrizd az oldalt és az error logot.')
    else:
        print('Frissítés kész. PythonAnywhere → Web → Reload, majd ellenőrizd az oldalt.')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--wsgi', help='A Web oldalon linkelt WSGI-fájl pontos útja; siker után újratöltést kér.')
    args = parser.parse_args()
    if sys.prefix == sys.base_prefix:
        parser.error('Előbb aktiváld a webalkalmazás környezetét: workon banki-env')
    if os.name != 'posix':
        parser.error('Ezt a scriptet a PythonAnywhere Bash konzoljában futtasd.')
    import fcntl
    os.umask(0o077)
    lock_dir = ROOT / 'backups'
    lock_dir.mkdir(exist_ok=True)
    with (lock_dir / '.pythonanywhere-update.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('Már fut egy frissítés.', file=sys.stderr)
            return 1
        try:
            update(args.wsgi)
        except (OSError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
            print(f'\nA frissítés megszakadt: {exc}', file=sys.stderr)
            print('Nincs automatikus visszaállítás. Javítsd a hibát az újratöltés előtt. '
                  'A mentés a backups mappában van, ha a mentési lépés sikerült. '
                  'Adatbázis-migráció után önmagában a Git visszaállítása nem elegendő.', file=sys.stderr)
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
