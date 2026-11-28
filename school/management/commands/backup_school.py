import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path
from datetime import datetime,timezone
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError

class Command(BaseCommand):
    help='Adatbázis és feltöltött fájlok mentése. Írás közben a szerkesztést szüneteltessétek.'
    def add_arguments(self,parser): parser.add_argument('--output',default='backups')
    def handle(self,*args,**options):
        if not Path(settings.DATABASES['default']['NAME']).is_file():
            raise CommandError('Az adatbázisfájl nem található.')
        output=Path(options['output']).resolve();output.mkdir(parents=True,exist_ok=True)
        stamp=datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        snapshot=output/f'.database-{stamp}.sqlite3'
        target=output/f'banki-mentes-{stamp}.zip'
        try:
            with closing(sqlite3.connect(settings.DATABASES['default']['NAME'])) as source,closing(sqlite3.connect(snapshot)) as dest:source.backup(dest)
            with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as archive:
                archive.write(snapshot,'school.sqlite3')
                if settings.MEDIA_ROOT.exists():
                    for file in settings.MEDIA_ROOT.rglob('*'):
                        if file.is_file() and not file.is_symlink():archive.write(file,'uploads/'+file.relative_to(settings.MEDIA_ROOT).as_posix())
        finally:
            snapshot.unlink(missing_ok=True)
        target.chmod(0o600)
        self.stdout.write(self.style.SUCCESS(f'Mentés elkészült: {target}'))
