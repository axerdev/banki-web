"""JSON vagy WordPress WXR import. Nincs automatikus távoli képletöltés / SSRF."""

import json
from datetime import datetime
from pathlib import Path
from defusedxml import ElementTree as ET
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.html import strip_tags
from django.utils.text import slugify
from school.models import Post
from school.security import clean_html


class Command(BaseCommand):
    help = "Hírek importálása JSON-ból vagy WordPress XML-exportból; alapból piszkozat, duplikált slug kimarad."

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument(
            "--publish",
            action="store_true",
            help="Az importált rekordok azonnali közzététele.",
        )
        parser.add_argument(
            "--dry-run", action="store_true", help="Ellenőrzés mentés nélkül."
        )

    def records(self, path):
        if path.suffix.lower() == ".json":
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                raise CommandError("A JSON gyökerének listának kell lennie.")
            return data
        if path.suffix.lower() != ".xml":
            raise CommandError("JSON vagy WordPress WXR XML fájl szükséges.")
        ns = {
            "wp": "http://wordpress.org/export/1.2/",
            "content": "http://purl.org/rss/1.0/modules/content/",
        }
        root = ET.parse(path).getroot()
        records = []
        for item in root.findall("./channel/item"):
            if item.findtext("wp:post_type", namespaces=ns) != "post":
                continue
            # Jelszóval védett vagy nem közzétett régi tartalom nem importálható véletlenül nyilvánosként.
            if item.findtext("wp:post_password", namespaces=ns):
                continue
            if item.findtext("wp:status", namespaces=ns) != "publish":
                continue
            date = item.findtext("wp:post_date_gmt", namespaces=ns) or ""
            records.append(
                {
                    "title": item.findtext("title") or "",
                    "slug": item.findtext("wp:post_name", namespaces=ns) or "",
                    "body": item.findtext("content:encoded", namespaces=ns) or "",
                    "source_url": item.findtext("link") or "",
                    "published_at": (
                        date.replace(" ", "T") + "Z"
                        if date and not date.startswith("0000")
                        else ""
                    ),
                }
            )
        return records

    def handle(self, file, publish, dry_run, **options):
        path = Path(file)
        if not path.is_file():
            raise CommandError("A fájl nem található.")
        if path.stat().st_size > 50 * 1024 * 1024:
            raise CommandError("Az import legfeljebb 50 MB lehet.")
        try:
            rows = self.records(path)
        except (ValueError, ET.ParseError, OSError) as error:
            raise CommandError(f"Nem olvasható import: {error}")
        created = skipped = 0
        with transaction.atomic():
            for number, row in enumerate(rows, 1):
                if not isinstance(row, dict):
                    raise CommandError(f"{number}. sor: objektum szükséges.")
                title = str(row.get("title", "")).strip()
                slug = slugify(row.get("slug") or title)[:220]
                if not title or not slug:
                    raise CommandError(
                        f"{number}. sor: cím és használható URL-név szükséges."
                    )
                if Post.objects.filter(slug=slug).exists():
                    skipped += 1
                    continue
                date = parse_datetime(str(row.get("published_at") or ""))
                if row.get("published_at") and not date:
                    raise CommandError(f"{number}. sor: ISO 8601 dátum szükséges.")
                date = date or timezone.now()
                if timezone.is_naive(date):
                    date = timezone.make_aware(date)
                body = clean_html(str(row.get("body", "")))
                category = row.get("category", "iskolai-elet")
                if category not in dict(Post.CATEGORIES):
                    category = "iskolai-elet"
                obj = Post(
                    title=title,
                    slug=slug,
                    excerpt=str(row.get("excerpt") or strip_tags(body))[:400],
                    body=body,
                    category=category,
                    published_at=date,
                    status="published" if publish else "draft",
                    source_url=str(row.get("source_url") or ""),
                )
                try:
                    obj.full_clean()
                except Exception as error:
                    raise CommandError(f"{number}. sor hibás: {error}") from error
                obj.save()
                created += 1
            if dry_run:
                transaction.set_rollback(True)
        self.stdout.write(
            self.style.SUCCESS(
                f'{"Próba: " if dry_run else ""}{created} új bejegyzés; {skipped} meglévő URL kihagyva. Állapot: {"közzétett" if publish else "piszkozat"}.'
            )
        )
        self.stdout.write(
            "A szöveg, cím, URL-név, dátum és forrás átkerült. A külső képek és beágyazások nem: ezeket ellenőrzés után az adminból töltsd fel."
        )
