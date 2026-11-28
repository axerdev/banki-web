import warnings
from pathlib import Path
from io import BytesIO
from uuid import uuid4
import bleach
from PIL import Image, UnidentifiedImageError
from django.core.exceptions import ValidationError

def upload_path(instance, filename):
    return f'{instance._meta.model_name}/{uuid4().hex}{Path(filename).suffix.lower()}'

def validate_image(value):
    was_closed = value.closed
    if value.size > 20 * 1024 * 1024:
        raise ValidationError('A kép legfeljebb 20 MB lehet.')
    suffix = Path(value.name).suffix.lower()
    if suffix not in {'.jpg', '.jpeg', '.png'}:
        raise ValidationError('Csak JPG vagy PNG kép tölthető fel.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            value.seek(0)
            im = Image.open(value)
            expected = 'PNG' if suffix == '.png' else 'JPEG'
            if im.format != expected or im.width * im.height > 60_000_000:
                raise ValidationError('Hibás képformátum vagy 60 megapixelnél nagyobb kép.')
            im.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValidationError('A fájl nem olvasható JPG/PNG kép.') from exc
    finally:
        value.seek(0)
        if was_closed: value.close()

def validate_pdf(value):
    was_closed = value.closed
    from pypdf import PdfReader
    if value.size > 50 * 1024 * 1024 or Path(value.name).suffix.lower() != '.pdf':
        raise ValidationError('Legfeljebb 50 MB-os PDF tölthető fel.')
    try:
        value.seek(0)
        if not value.read(8).startswith(b'%PDF-'):
            raise ValueError('Invalid header')
        value.seek(0)
        reader = PdfReader(value, strict=True)
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 400:
            raise ValueError('Invalid page count or encryption')
    except Exception as exc:
        raise ValidationError('Olvasható, jelszó nélküli PDF szükséges, 1–400 oldallal.') from exc
    finally:
        value.seek(0)
        if was_closed: value.close()

def normalized_pdf(value):
    """Only page content is retained; document actions and annotations are removed."""
    from pypdf import PdfReader, PdfWriter
    from django.core.files.base import ContentFile
    validate_pdf(value)
    reader = PdfReader(value, strict=True)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page, excluded_keys=['/Annots', '/AA', '/OpenAction'])
    result = BytesIO()
    writer.write(result)
    return ContentFile(result.getvalue(), name='document.pdf')

def clean_html(value):
    return bleach.clean(value or '', tags=['p', 'br', 'strong', 'b', 'em', 'i', 'ul', 'ol', 'li',
        'h2', 'h3', 'blockquote', 'a'], attributes={'a': ['href', 'title']},
        protocols=['http', 'https', 'mailto', 'tel'], strip=True)


def validate_timetable(value):
    """Eredetit megőrző feltöltés; csak ellenőrzött képek és PDF-ek."""
    if Path(value.name).suffix.lower() == '.pdf':
        validate_pdf(value)
    else:
        validate_image(value)
