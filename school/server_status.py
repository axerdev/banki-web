"""Privát állapotlap; a HTTP-folyamat csak sorba állít, nem vezérel szolgáltatást."""
import os
import platform
import shutil
import subprocess
import time
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import connection
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .cms import staff
from .models import ServerOperation

STARTED = time.monotonic()


def worker_online(job):
    return bool(job.heartbeat and job.heartbeat > timezone.now() - timedelta(seconds=30))


def git_value(*args):
    try:
        return subprocess.run(['git', *args], cwd=settings.BASE_DIR, check=True,
                              capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return 'Nem elérhető'


@staff
@require_GET
def status(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    job = ServerOperation.objects.filter(pk=1).first() or ServerOperation(pk=1)
    with connection.cursor() as cursor:
        cursor.execute('SELECT 1')
        database_ok = cursor.fetchone()[0] == 1
    try:
        free_gb = round(shutil.disk_usage(settings.DATA_DIR).free / 1024**3, 1)
    except OSError:
        free_gb = None
    return render(request, 'cms/status.html', {
        'title': 'Szerver státusz', 'job': job, 'online': worker_online(job),
        'enabled': settings.SERVER_CONTROL_ENABLED,
        'busy': job.state in ('queued', 'running'), 'database_ok': database_ok,
        'platform': platform.system(), 'python': platform.python_version(),
        'pid': os.getpid(), 'uptime': timedelta(seconds=int(time.monotonic() - STARTED)),
        'free_gb': free_gb, 'commit': git_value('rev-parse', '--short', 'HEAD'),
        'branch': git_value('branch', '--show-current'),
    })


@staff
@require_POST
def action(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    operation = request.POST.get('operation')
    if operation not in ('restart', 'update') or request.POST.get('confirm') != 'yes':
        messages.error(request, 'Válassz műveletet, és erősítsd meg az indítást.')
        return redirect('cms-status')
    job, _ = ServerOperation.objects.get_or_create(pk=1)
    if not settings.SERVER_CONTROL_ENABLED or not worker_online(job):
        messages.error(request, 'A vezérlés nincs engedélyezve vagy a háttérfolyamat nem elérhető.')
    elif ServerOperation.objects.filter(pk=1).exclude(state__in=['queued', 'running']).update(
        operation=operation, state='queued', requested_by=request.user.get_username(),
        requested_at=timezone.now(), finished_at=None, result='',
    ):
        messages.success(request, 'A művelet sorba állítva. Frissítsd az oldalt az eredményhez.')
    else:
        messages.warning(request, 'Már van várakozó vagy futó művelet.')
    return redirect('cms-status')
