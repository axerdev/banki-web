from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from .security import RichTextField, SafeImageField, validate_pdf, document_path


class SiteSettings(models.Model):
    name = models.CharField("Iskola neve", max_length=120, default="Tér Gimnázium")
    short_name = models.CharField("Rövid név / logó", max_length=24, default="TÉR")
    subtitle = models.CharField(
        "Név alatti sor", max_length=100, default="GIMNÁZIUM ÉS KÖZÖSSÉG"
    )
    hero_title = models.CharField(
        "Főoldal főcíme", max_length=150, default="Teret adunk\na jövődnek."
    )
    hero_intro = models.TextField(
        "Főoldal bevezető",
        default="Kíváncsiság, tudás, közösség. Egy iskola, ahol kérdezni ér, alkotni jó, és a saját utadat is megtalálhatod.",
    )
    hero_image = SafeImageField("Főoldali fénykép", upload_to="school/", blank=True)
    hero_image_alt = models.CharField(
        "Kép leírása", max_length=200, default="Az iskola épülete"
    )
    history_title = models.CharField(
        "Történet címe", max_length=150, default="Egy hely.\nSok történet."
    )
    history = RichTextField("Az iskola története", blank=True)
    building_text = RichTextField("Az épület bemutatása", blank=True)
    announcement = models.CharField("Felső információs sáv", max_length=200, blank=True)
    announcement_label = models.CharField(
        "Információs sáv linkfelirata", max_length=50, default="Részletek"
    )
    announcement_url = models.URLField(
        "Információs sáv linkje",
        blank=True,
        help_text="Csak teljes https:// vagy http:// cím.",
    )
    admission_intro = models.TextField("Felvételi bevezető", blank=True)
    current_intro = models.TextField("Aktuális bevezető", blank=True)
    alumni_intro = models.TextField("Öregdiák bevezető", blank=True)
    address = models.CharField("Cím", max_length=200, blank=True)
    email = models.EmailField("E-mail", blank=True)
    phone = models.CharField("Telefonszám", max_length=40, blank=True)
    office_hours = models.CharField(
        "Titkárság ügyfélfogadása", max_length=100, blank=True
    )
    demo_mode = models.BooleanField("Mintatartalom jelzése", default=True)

    class Meta:
        verbose_name = "Arculat és alapszövegek"
        verbose_name_plural = "Arculat és alapszövegek"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class OrderedModel(models.Model):
    order = models.PositiveIntegerField("Sorrend", default=0)

    class Meta:
        abstract = True
        ordering = ["order", "pk"]


class InfoPage(OrderedModel):
    title = models.CharField("Cím", max_length=150)
    slug = models.SlugField("URL-név", unique=True)
    body = RichTextField("Tartalom")
    published = models.BooleanField("Nyilvános", default=False)
    in_footer = models.BooleanField("Megjelenik a láblécben", default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta(OrderedModel.Meta):
        verbose_name = "Tájékoztató oldal"
        verbose_name_plural = "Tájékoztató oldalak"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("page", args=[self.slug])


class PostQuerySet(models.QuerySet):
    def live(self):
        return self.filter(status="published", published_at__lte=timezone.now())


class Post(models.Model):
    CATEGORIES = [
        ("iskolai-elet", "Iskolai élet"),
        ("eredmenyek", "Eredmények"),
        ("felveteli", "Felvételi"),
        ("kozerdeku", "Közérdekű"),
    ]
    title = models.CharField("Cím", max_length=200)
    slug = models.SlugField("URL-név", max_length=220, unique=True)
    excerpt = models.TextField("Rövid bevezető", max_length=400)
    body = RichTextField("Szöveg")
    cover = SafeImageField("Borítókép", upload_to="news/", blank=True)
    cover_alt = models.CharField("Borítókép leírása", max_length=200, blank=True)
    category = models.CharField(
        "Kategória", max_length=30, choices=CATEGORIES, default="iskolai-elet"
    )
    status = models.CharField(
        "Állapot",
        max_length=12,
        choices=[("draft", "Piszkozat"), ("published", "Közzétett")],
        default="draft",
    )
    published_at = models.DateTimeField("Megjelenés időpontja", default=timezone.now)
    featured = models.BooleanField("Kiemelt", default=False)
    source_url = models.URLField("Eredeti bejegyzés címe", blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    objects = PostQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-pk"]
        verbose_name = "Hír / blogbejegyzés"
        verbose_name_plural = "Hírek / blogbejegyzések"
        indexes = [models.Index(fields=["status", "published_at"])]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("post", args=[self.slug])


class PostImage(OrderedModel):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="images")
    image = SafeImageField("Kép", upload_to="news/gallery/")
    caption = models.CharField("Képaláírás / akadálymentes leírás", max_length=200)

    class Meta(OrderedModel.Meta):
        verbose_name = "Galériakép"
        verbose_name_plural = "Galériaképek"

    def __str__(self):
        return self.caption


class Album(OrderedModel):
    title = models.CharField("Cím", max_length=150)
    slug = models.SlugField("URL-név", unique=True)
    year = models.PositiveIntegerField(
        "Év", validators=[MinValueValidator(1800), MaxValueValidator(2200)]
    )
    kind = models.CharField(
        "Típus",
        max_length=16,
        choices=[
            ("tablo", "Tabló"),
            ("class", "Osztálykép"),
            ("building", "Épület / termek"),
        ],
    )
    description = models.TextField("Leírás", blank=True)
    published = models.BooleanField("Nyilvános", default=False)

    class Meta(OrderedModel.Meta):
        verbose_name = "Képalbum"
        verbose_name_plural = "Képalbumok"

    def __str__(self):
        return f"{self.title} · {self.year}"

    def get_absolute_url(self):
        return reverse("album", args=[self.slug])


class AlbumImage(OrderedModel):
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name="images")
    image = SafeImageField("Kép", upload_to="albums/")
    caption = models.CharField("Képaláírás / akadálymentes leírás", max_length=200)

    class Meta(OrderedModel.Meta):
        verbose_name = "Albumkép"
        verbose_name_plural = "Albumképek"

    def __str__(self):
        return self.caption


class Teacher(OrderedModel):
    name = models.CharField("Név", max_length=100)
    subjects = models.CharField("Tantárgyak", max_length=200)
    role = models.CharField("Feladat / osztályfőnökség", max_length=150, blank=True)
    email = models.EmailField("Nyilvános iskolai e-mail", blank=True)
    active = models.BooleanField("Megjelenik", default=True)

    class Meta(OrderedModel.Meta):
        verbose_name = "Tanár"
        verbose_name_plural = "Tanárok"

    def __str__(self):
        return self.name


class Program(OrderedModel):
    title = models.CharField("Képzés neve", max_length=150)
    code = models.CharField("Tanulmányi terület kódja", max_length=20)
    slug = models.SlugField("URL-név", unique=True)
    duration = models.CharField("Képzés hossza", max_length=40, default="4 év")
    intro = models.TextField("Rövid ismertető", max_length=400)
    body = RichTextField("Részletes ismertető")
    published = models.BooleanField("Nyilvános", default=False)

    class Meta(OrderedModel.Meta):
        verbose_name = "Képzés"
        verbose_name_plural = "Képzések"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("program", args=[self.slug])


class Document(OrderedModel):
    title = models.CharField("Cím", max_length=150)
    kind = models.CharField(
        "Típus",
        max_length=16,
        choices=[
            ("timetable", "Órarend"),
            ("jubilee", "Jubileumi könyv"),
            ("school", "Iskolai dokumentum"),
            ("admission", "Felvételi dokumentum"),
        ],
    )
    label = models.CharField(
        "Osztály / tanév / rövid jelölés", max_length=60, blank=True
    )
    description = models.TextField("Leírás", blank=True)
    file = models.FileField("PDF", upload_to=document_path, validators=[validate_pdf])
    published = models.BooleanField("Nyilvános", default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta(OrderedModel.Meta):
        verbose_name = "Dokumentum / órarend"
        verbose_name_plural = "Dokumentumok / órarendek"

    def __str__(self):
        return self.title


class Event(OrderedModel):
    title = models.CharField("Esemény", max_length=150)
    date = models.DateField("Dátum")
    detail = models.CharField("Időpont / helyszín", max_length=120, blank=True)
    published = models.BooleanField("Nyilvános", default=False)

    class Meta(OrderedModel.Meta):
        verbose_name = "Fontos dátum"
        verbose_name_plural = "Fontos dátumok"
        ordering = ["date", "order"]

    def __str__(self):
        return self.title
