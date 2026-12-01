"""A bankis.hu nyilvános, helyben tárolt tartalma a normál oldalhoz."""
import csv
import re
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.files.storage import default_storage
from django.utils import timezone
from django.utils.html import format_html

from .models import GalleryImage, Post, Program, SchoolClass, SchoolYear, Teacher


def install_image(relative):
    source = settings.BASE_DIR / 'assets' / 'school' / relative
    target = 'bankis/' + Path(relative).as_posix()
    if not default_storage.exists(target):
        with source.open('rb') as stream:
            target = default_storage.save(target, File(stream))
    return target


def gallery_image(filename, caption, album):
    image = install_image(filename)
    return GalleryImage.objects.get_or_create(
        image=image, defaults={'name': caption, 'album': album, 'published': True}
    )[0]


def load_bankis(content, old_programs):
    assets = settings.BASE_DIR / 'assets' / 'school'
    with (assets / 'tanarok.csv').open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream, delimiter=';'):
            name = row.pop('name')
            Teacher.objects.get_or_create(name=name, defaults={**row, 'published': True})

    for row in content['programs']:
        defaults = {**row, 'published': True}
        name = defaults.pop('name')
        program, created = Program.objects.get_or_create(name=name, defaults=defaults)
        if not created and name in old_programs:
            # Csak a korábbi telepítő pontosan egyező, érintetlen piszkozatát frissítjük.
            Program.objects.filter(pk=program.pk, **old_programs[name]).update(**defaults)

    for year_name, names in content['classes'].items():
        year, _ = SchoolYear.objects.get_or_create(name=year_name)
        for name in names:
            SchoolClass.objects.get_or_create(year=year, name=name, defaults={'published': True})

    archive, _ = SchoolYear.objects.get_or_create(name='2025/2026')
    for photo in sorted((assets / 'osztalyok-2025-2026').glob('*_1.jpg')):
        grade, letter = re.fullmatch(r'(\d+)([A-Za-z]+)_1', photo.stem).groups()
        name = f'{grade}.{letter}'
        image = install_image(photo.relative_to(assets))
        school_class, created = SchoolClass.objects.get_or_create(
            year=archive, name=name, defaults={'published': True, 'photo': image}
        )
        if not created:
            SchoolClass.objects.filter(pk=school_class.pk, photo='').update(photo=image)

    gallery_image('regi-iskola.jpg', 'Az iskola régi épülete', 'building')
    gallery_image('uvegcsiszolok.jpg', 'Üvegcsiszolást tanuló osztály az oktatójával', 'life')
    for row in content['posts']:
        cover = gallery_image(row['photo'], row['caption'], 'life')
        if Post.objects.filter(source_url=row['url']).exists():
            continue
        Post.objects.get_or_create(import_key='bankis:' + row['url'], defaults={
            'source_url': row['url'], 'title': row['title'], 'summary': row['summary'],
            'body': format_html('<p>{}</p>', row['body']), 'gallery_cover': cover,
            'category': 'events', 'published': True,
            'date': timezone.make_aware(datetime.fromisoformat(row['date'])),
        })
