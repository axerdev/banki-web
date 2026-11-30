"""Külön szolgáltatásként futó vezérlő. A konfiguráció csak helyben módosítható."""
import json
import logging
import subprocess
import time
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from school.models import ServerOperation

logger = logging.getLogger(__name__)


def load_commands():
    try:
        config = json.loads(Path(settings.SERVER_CONTROL_CONFIG).read_text(encoding='utf-8'))
        commands = {key: config[key] for key in ('restart', 'update')}
        for argv in commands.values():
            if not isinstance(argv, list) or not argv or any(not isinstance(v, str) or not v for v in argv):
                raise ValueError('A parancs nem üres szöveges argumentumlista legyen.')
            if not Path(argv[0]).is_absolute():
                raise ValueError('A futtatható fájlhoz abszolút út szükséges.')
        return commands
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise CommandError('Hibás vagy hiányzó SERVER_CONTROL_CONFIG.') from exc


def run_pending(commands):
    ServerOperation.objects.get_or_create(pk=1)
    ServerOperation.objects.filter(pk=1).update(heartbeat=timezone.now())
    if not ServerOperation.objects.filter(pk=1, state='queued').update(state='running'):
        return False
    job = ServerOperation.objects.get(pk=1)
    logger.warning('Szervervezérlés: %s, kérte: %s', job.operation, job.requested_by)
    try:
        # A kimenet kizárólag a worker szolgáltatásnaplójába kerül, soha a webre.
        # Nincs shell, nincs a HTTP-kérésből származó parancs vagy argumentum.
        with subprocess.Popen(commands[job.operation], cwd=settings.BASE_DIR,
                              stdin=subprocess.DEVNULL) as process:
            while process.poll() is None:
                ServerOperation.objects.filter(pk=1).update(heartbeat=timezone.now())
                time.sleep(2)
            code = process.returncode
        state = 'succeeded' if code == 0 else 'failed'
        result = 'A művelet befejeződött.' if code == 0 else f'Hiba (kilépési kód: {code}). Ellenőrizd a worker naplóját.'
    except (OSError, KeyError):
        logger.exception('A vezérlési parancs nem indítható.')
        state, result = 'failed', 'A művelet nem indítható. Ellenőrizd a worker naplóját.'
    ServerOperation.objects.filter(pk=1).update(
        state=state, result=result, finished_at=timezone.now(), heartbeat=timezone.now())
    return True


class Command(BaseCommand):
    help = 'Szervervezérlési feladatok feldolgozása. Egy külön szolgáltatáspéldányban futtasd.'

    def add_arguments(self, parser):
        parser.add_argument('--once', action='store_true')

    def handle(self, once=False, **options):
        if not settings.SERVER_CONTROL_ENABLED:
            raise CommandError('SERVER_CONTROL_ENABLED=1 szükséges.')
        commands = load_commands()
        while True:
            run_pending(commands)
            if once:
                return
            time.sleep(2)
