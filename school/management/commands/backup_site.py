import sqlite3
import tarfile
import tempfile
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Konzisztens SQLite-mentés és média archívum. Bizalmas: jelszóhasheket és TOTP-kulcsokat tartalmaz."

    def add_arguments(self, parser):
        parser.add_argument("destination")

    def handle(self, destination, **options):
        output = Path(destination).resolve()
        if output.exists():
            raise CommandError("A cél már létezik; másik fájlnevet válassz.")
        if output.is_relative_to(settings.MEDIA_ROOT.resolve()):
            raise CommandError("Nyilvános média alá nem menthetünk adatbázist.")
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "db.sqlite3"
            with sqlite3.connect(
                settings.DATABASES["default"]["NAME"]
            ) as src, sqlite3.connect(db) as dst:
                src.backup(dst)
            # Azonnal 0600 joggal nyílik meg; a média feltöltését a mentés idejére szüneteltessük.
            import os

            fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as raw, tarfile.open(
                fileobj=raw, mode="w:gz"
            ) as archive:
                archive.add(db, arcname="db.sqlite3")
                if settings.MEDIA_ROOT.exists():
                    archive.add(settings.MEDIA_ROOT, arcname="media")
        self.stdout.write(
            self.style.SUCCESS(
                "Mentés elkészült. Másold külön, védett helyre; a .env titkait külön őrizd."
            )
        )
