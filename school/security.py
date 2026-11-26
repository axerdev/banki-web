"""Közös HTML-tisztítás és feltöltés-ellenőrzés; az import is ezt használja."""

from io import BytesIO
from pathlib import Path
from uuid import uuid4
import warnings
import ipaddress
import nh3
from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.exceptions import ValidationError
from django.conf import settings
from django.core.files.base import ContentFile
from django.db.models import ImageField, TextField
from django.db.models.fields.files import ImageFieldFile

ALLOWED_TAGS = {
    "p",
    "br",
    "strong",
    "em",
    "b",
    "i",
    "u",
    "h2",
    "h3",
    "h4",
    "ul",
    "ol",
    "li",
    "a",
    "blockquote",
    "hr",
}


def client_ip(request):
    # A csomag egyetlen megbízható proxyt (Caddy) enged az alkalmazás elé.
    # A Caddy által hozzáfűzött utolsó cím a mérvadó, nem a kliens első XFF-értéke.
    address = request.META.get("REMOTE_ADDR", "")
    if settings.SECURE_PROXY_SSL_HEADER and request.META.get("HTTP_X_FORWARDED_FOR"):
        address = request.META["HTTP_X_FORWARDED_FOR"].split(",")[-1].strip()
    try:
        return str(ipaddress.ip_address(address))
    except ValueError:
        return None


def clean_html(value):
    return nh3.clean(
        value or "",
        tags=ALLOWED_TAGS,
        attributes={"a": {"href", "title"}},
        url_schemes={"https", "http", "mailto", "tel"},
        link_rel="noopener noreferrer",
    )


class RichTextField(TextField):
    def pre_save(self, model_instance, add):
        value = clean_html(super().pre_save(model_instance, add))
        setattr(model_instance, self.attname, value)
        return value


def validate_image(file):
    if file.size > 12 * 1024 * 1024:
        raise ValidationError("Egy kép legfeljebb 12 MB lehet.")
    try:
        file.seek(0)
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(file) as image:
                if (
                    image.format not in {"JPEG", "PNG", "WEBP"}
                    or image.width * image.height > 24_000_000
                ):
                    raise ValidationError(
                        "JPG, PNG vagy WebP képet válassz, legfeljebb 24 megapixel méretben."
                    )
                image.verify()
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise ValidationError("Nem olvasható vagy túl nagy képfájl.")
    finally:
        file.seek(0)


class SafeImageFile(ImageFieldFile):
    def save(self, name, content, save=True):
        validate_image(content)
        with Image.open(content) as image:
            image = ImageOps.exif_transpose(image)
            image.thumbnail((2600, 2600))
            image = image.convert("RGB")
            output = BytesIO()
            image.save(output, format="WEBP", quality=88, method=4)
        # Újrakódolás: EXIF/helyadatok és beágyazott egyéb fájladatok nélkül.
        super().save(f"{uuid4().hex}.webp", ContentFile(output.getvalue()), save)


class SafeImageField(ImageField):
    attr_class = SafeImageFile

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if validate_image not in self.validators:
            self.validators.append(validate_image)


def validate_pdf(file):
    if file.size > 25 * 1024 * 1024:
        raise ValidationError("A PDF legfeljebb 25 MB lehet.")
    file.seek(0)
    header = file.read(5)
    file.seek(0)
    if Path(file.name).suffix.lower() != ".pdf" or header != b"%PDF-":
        raise ValidationError("Kizárólag PDF-dokumentum tölthető fel.")


def document_path(instance, filename):
    return f"documents/{uuid4().hex}.pdf"
