"""Rögzített telepítési folyamat Linuxra és Windowsra, shell nélkül.

Használat: a venv Pythonjával update_site.py /védett/control.json
A konfiguráció stop/start argumentumlistákat és branch értéket tartalmaz.
Hiba esetén a szolgáltatás leállva marad, a részleges telepítést nem indítjuk el.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent


def run(argv, capture=False):
    return subprocess.run(argv, cwd=ROOT, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          stdin=subprocess.DEVNULL, timeout=1800,
                          env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})


def deploy(config):
    branch = config['branch']
    run(['git', 'check-ref-format', '--branch', branch])
    if run(['git', 'branch', '--show-current'], True).stdout.strip() != branch:
        raise RuntimeError('Nem a konfigurált Git-ág van kiválasztva.')
    if run(['git', 'status', '--porcelain'], True).stdout.strip():
        raise RuntimeError('Helyi változások vannak; előbb rendezd őket.')
    run(['git', 'fetch', 'origin', branch])
    # Csak a most letöltött, ellenőrzött commit települhet.
    target = run(['git', 'rev-parse', 'FETCH_HEAD'], True).stdout.strip()
    run(['git', 'merge-base', '--is-ancestor', 'HEAD', target])
    for key in ('stop', 'start'):
        argv = config[key]
        if not isinstance(argv, list) or not argv or any(not isinstance(v, str) or not v for v in argv) or not Path(argv[0]).is_absolute():
            raise ValueError('A start/stop abszolút programutat tartalmazó argumentumlista legyen.')
    python = sys.executable
    run(config['stop'])
    backup = ROOT / 'backups' / (datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex + '.tar.gz')
    run([python, 'manage.py', 'backup_site', str(backup)])
    run(['git', 'merge', '--ff-only', target])
    run([python, '-m', 'pip', 'install', '-r', 'requirements.lock.txt'])
    run([python, 'manage.py', 'check'])
    run([python, 'manage.py', 'migrate', '--noinput'])
    run([python, 'manage.py', 'collectstatic', '--noinput'])
    run(config['start'])


if __name__ == '__main__':
    try:
        deploy(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
    except Exception as exc:
        print(f'A frissítés megszakadt: {exc}. Ellenőrizd a szolgáltatást és a mentést.', file=sys.stderr)
        sys.exit(1)
