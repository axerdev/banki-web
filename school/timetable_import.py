"""Korlátos, hálózati hozzáférés nélküli aSc XML / CSV beolvasás.

A kép megjelenése és az óraadatok két külön forrás. Importnál minden sort
ellenőrzünk, hiba esetén semmit nem mentünk; más osztály adata nem kerül ki.
"""
import csv
import io
import re
from datetime import time
from pathlib import Path
from defusedxml import ElementTree as ET
from django.core.exceptions import ValidationError
from .models import TimetableEntry

CSV_FIELDS = ['nap','ora','hossz','kezdes','vege','tantargy','tanar','terem','csoport','hetek']
MAX_ROWS = 2000


def clock(value):
    parts = value.strip().split(':')
    if len(parts) != 2:
        raise ValueError('Az időpont ÓÓ:PP formátumú legyen.')
    return time(int(parts[0]), int(parts[1]))


def checked(rows):
    if not rows:
        raise ValidationError('Nem található tanóra a kiválasztott osztályhoz.')
    if len(rows) > MAX_ROWS:
        raise ValidationError('Osztályonként legfeljebb 2000 órarendi bejegyzés importálható.')
    seen = set()
    for n, row in enumerate(rows, 1):
        entry = TimetableEntry(**row)
        try:
            entry.full_clean(exclude=['timetable'], validate_unique=False, validate_constraints=False)
        except ValidationError as exc:
            raise ValidationError(f'{n}. tanóra: {"; ".join(exc.messages)}') from exc
        fingerprint = tuple(sorted(row.items()))
        if fingerprint in seen:
            raise ValidationError(f'{n}. tanóra: ismétlődő bejegyzés. Az import nem történt meg.')
        seen.add(fingerprint)
    return rows


def parse_csv(raw):
    text = raw.decode('utf-8-sig')
    reader = csv.DictReader(io.StringIO(text), delimiter=';')
    if reader.fieldnames != CSV_FIELDS:
        raise ValidationError('A CSV fejlécének meg kell egyeznie a letölthető mintával; UTF-8, pontosvesszős fájl szükséges.')
    rows = []
    for n, row in enumerate(reader, 2):
        if n > MAX_ROWS + 1:
            raise ValidationError('Túl sok CSV-sor.')
        if None in row or any(value is None for value in row.values()):
            raise ValidationError(f'Hibás CSV-oszlopszám a(z) {n}. sorban.')
        rows.append(dict(day=int(row['nap']), period=int(row['ora']), period_count=int(row['hossz']),
            starts=clock(row['kezdes']), ends=clock(row['vege']), subject=row['tantargy'].strip(),
            teacher=row['tanar'].strip(), room=row['terem'].strip(), group=row['csoport'].strip(), weeks=row['hetek'].strip() or '1'))
    return checked(rows)


def parse_xml(raw, class_name):
    root = ET.fromstring(raw, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    if root.tag != 'timetable':
        raise ValidationError('aSc Timetables XML export szükséges (timetable gyökérelemmel).')
    if sum(1 for _ in root.iter()) > 60000:
        raise ValidationError('Az XML túl sok elemet tartalmaz.')
    def table(name, tag, key='id'):
        result = {}
        for el in root.findall(f'./{name}/{tag}'):
            ident = el.get(key)
            if not ident or ident in result:
                raise ValidationError(f'Hiányzó vagy ismételt azonosító: {name}.')
            result[ident] = dict(el.attrib)
        return result
    classes = table('classes','class')
    matched = [key for key,val in classes.items() if class_name.casefold() in (val.get('name','').casefold(),val.get('short','').casefold())]
    if len(matched) != 1:
        choices = ', '.join(v.get('name',k) for k,v in list(classes.items())[:12])
        raise ValidationError(f'Az XML-ben nem egyértelmű az osztály: {class_name}. Add meg az XML-ben szereplő nevet! Példák: {choices}')
    selected = matched[0]
    lessons = table('lessons','lesson')
    subjects = table('subjects','subject')
    teachers = table('teachers','teacher')
    rooms = table('classrooms','classroom')
    groups = table('groups','group')
    periods = table('periods','period','period')
    def ids(attrs, name):
        return [p.strip() for p in attrs.get(name+'ids',attrs.get(name+'id','')).split(',') if p.strip()]
    def names(lookup, keys, label):
        result = []
        for key in keys:
            if key not in lookup:
                raise ValidationError(f'Ismeretlen {label} azonosító az XML-ben: {key}.')
            val = lookup[key]
            result.append(val.get('name') or ' '.join(filter(None,[val.get('firstname'),val.get('lastname')])) or val.get('short') or key)
        return '; '.join(result)
    rows = []
    for card in root.findall('./cards/card'):
        lesson_id = card.get('lessonid')
        if lesson_id and lesson_id not in lessons:
            raise ValidationError(f'Hiányzó tanóra-hivatkozás: {lesson_id}.')
        attrs = {**lessons.get(lesson_id,{}), **card.attrib}
        group_ids = ids(attrs,'group')
        class_ids = ids(attrs,'class')
        for key in group_ids:
            if key not in groups:
                raise ValidationError(f'Hiányzó csoport: {key}.')
        if not class_ids:
            class_ids = [groups[k].get('classid') for k in group_ids]
        if selected not in class_ids:
            continue
        if attrs.get('terms') and set(attrs['terms']) != {'1'}:
            raise ValidationError('Több féléves beosztás: exportálj egyetlen félévet, külön órarendkiadásként!')
        if 'days' in attrs:
            mask = attrs['days']
            if not re.fullmatch('[01]{5}', mask):
                raise ValidationError('Csak hétfő–péntek, ötnapos aSc export importálható.')
            days = [n+1 for n,x in enumerate(mask) if x=='1']
        elif attrs.get('day'):
            days = [int(attrs['day'])]
        else:
            raise ValidationError('Hiányzó nap az aSc órában. A be nem osztott órák nem importálhatók.')
        if not days:
            raise ValidationError('Nap nélküli óra az XML-ben. Ellenőrizd az aSc beosztását!')
        period = int(attrs['period'])
        length = int(attrs.get('durationperiods') or attrs.get('periodspercard') or 1)
        first, last = periods.get(str(period)), periods.get(str(period+length-1))
        if not first or not last or not first.get('starttime') or not last.get('endtime'):
            raise ValidationError('Az XML nem tartalmaz megfelelő csengetési időket (period, starttime, endtime).')
        selected_groups = [k for k in group_ids if groups[k].get('classid') in (None,selected)]
        for day in days:
            rows.append(dict(day=day,period=period,period_count=length,starts=clock(first['starttime']),ends=clock(last['endtime']),
                subject=names(subjects,ids(attrs,'subject'),'tantárgy'),teacher=names(teachers,ids(attrs,'teacher'),'tanár'),
                room=names(rooms,ids(attrs,'classroom'),'terem'),group=names(groups,selected_groups,'csoport'),weeks=attrs.get('weeks') or '1'))
    return checked(rows)


def parse_data(file, class_name):
    if file.size > 10*1024*1024:
        raise ValidationError('Az adatfájl legfeljebb 10 MB lehet.')
    suffix = Path(file.name).suffix.lower()
    if suffix not in ('.xml','.csv'):
        raise ValidationError('Kereshető adatokhoz aSc XML vagy a mellékelt minta szerinti CSV szükséges.')
    try:
        file.seek(0)
        raw = file.read(10*1024*1024+1)
        return parse_xml(raw,class_name) if suffix == '.xml' else parse_csv(raw)
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError('Az adatfájl nem olvasható ebben a formátumban. Ellenőrizd az XML/CSV mezőit, az időpontokat és az UTF-8 kódolást!') from exc
    finally:
        file.seek(0)
