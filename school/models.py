from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from .validators import upload_path, validate_image, validate_pdf, validate_timetable, clean_html

class Named(models.Model):
    name = models.CharField('Megnevezés', max_length=180)
    class Meta:
        abstract = True
        ordering = ['name']
    def __str__(self):
        return self.name

class SchoolYear(Named):
    name = models.CharField('Tanév (pl. 2026/2027)', max_length=9, unique=True)
    class Meta:
        ordering = ['-name']
        verbose_name = 'tanév'
        verbose_name_plural = 'tanévek'

class Teacher(Named):
    name = models.CharField('Tanár neve', max_length=180)
    subjects = models.CharField('Oktatott tantárgyak', max_length=300)
    role = models.CharField('Beosztás', max_length=180, blank=True)
    published = models.BooleanField('Nyilvános', default=True)
    class Meta(Named.Meta):
        verbose_name = 'oktató'
        verbose_name_plural = 'oktatók'

class Program(Named):
    kind = models.CharField('Képzés típusa', max_length=80, choices=[('Gimnázium','Gimnázium'),('Technikum','Technikum'),('Szakképző iskola','Szakképző iskola')])
    code = models.CharField('Tagozatkód', max_length=20, blank=True)
    duration = models.CharField('Képzési idő', max_length=50)
    description = models.TextField('Ismertető')
    published = models.BooleanField('Közzétett', default=False)
    class Meta(Named.Meta):
        verbose_name = 'képzés'
        verbose_name_plural = 'képzések'

class SchoolClass(Named):
    name = models.CharField('Osztály', max_length=50)
    year = models.ForeignKey(SchoolYear, on_delete=models.PROTECT, verbose_name='Tanév')
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Osztályfőnök')
    program = models.ForeignKey(Program, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Képzés')
    student_count = models.PositiveSmallIntegerField('Létszám', default=0, validators=[MaxValueValidator(60)])
    photo = models.ImageField('Osztálykép', upload_to=upload_path, validators=[validate_image], blank=True)
    published = models.BooleanField('Közzétett', default=False)
    class Meta(Named.Meta):
        verbose_name = 'osztály'
        verbose_name_plural = 'osztályok'
        constraints = [models.UniqueConstraint(fields=['name','year'], name='unique_class_year')]
    def __str__(self):
        return f'{self.name} · {self.year}'

class Tableau(models.Model):
    class_name = models.CharField('Osztály megnevezése', max_length=80)
    year = models.PositiveSmallIntegerField('Ballagás éve', validators=[MinValueValidator(1900),MaxValueValidator(2200)])
    image = models.ImageField('Tablókép', upload_to=upload_path, validators=[validate_image])
    published = models.BooleanField('Közzétett', default=False)
    class Meta:
        ordering = ['-year', 'class_name']
        verbose_name = 'tabló'
        verbose_name_plural = 'tablók'
    def __str__(self):
        return f'{self.year} · {self.class_name}'

class Book(Named):
    name = models.CharField('Könyv címe', max_length=180, default='Jubileumi könyv')
    pdf = models.FileField('PDF fájl', upload_to=upload_path, validators=[validate_pdf])
    published = models.BooleanField('Közzétett', default=False)
    updated = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ['-updated']
        verbose_name = 'jubileumi könyv'
        verbose_name_plural = 'jubileumi könyvek'
        constraints = [models.UniqueConstraint(fields=['published'],condition=models.Q(published=True),name='one_public_jubilee_book')]

class Document(Named):
    pdf = models.FileField('PDF fájl', upload_to=upload_path, validators=[validate_pdf])
    published = models.BooleanField('Közzétett', default=False)
    class Meta(Named.Meta):
        verbose_name = 'dokumentum'
        verbose_name_plural = 'dokumentumok'

class GalleryImage(Named):
    ALBUMS = [('building','Iskola épülete'),('rooms','Tantermek és műhelyek'),('life','Iskolai élet')]
    name = models.CharField('Kép leírása / akadálymentes képszöveg', max_length=180)
    album = models.CharField('Album', max_length=20, choices=ALBUMS, default='life')
    image = models.ImageField('Kép', upload_to=upload_path, validators=[validate_image])
    published = models.BooleanField('Közzétett', default=False)
    class Meta(Named.Meta):
        verbose_name = 'galériakép'
        verbose_name_plural = 'galériaképek'

class Post(models.Model):
    CATEGORIES = [('news','Általános hírek'),('admissions','Felvételizőknek'),('events','Események')]
    title = models.CharField('Bejegyzés címe', max_length=240)
    category = models.CharField('Kategória', max_length=20, choices=CATEGORIES, default='news')
    cover = models.ImageField('Borítókép feltöltése', upload_to=upload_path, validators=[validate_image], blank=True)
    gallery_cover = models.ForeignKey(GalleryImage, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Vagy válassz a galériából')
    gallery = models.ManyToManyField(GalleryImage, blank=True, related_name='posts', verbose_name='Bejegyzés képgalériája')
    summary = models.CharField('Rövid összefoglaló', max_length=350, blank=True)
    body = models.TextField('Bejegyzés szövege')
    author_name = models.CharField('Szerző', max_length=120, blank=True)
    date = models.DateTimeField('Megjelenés időpontja', default=timezone.now)
    published = models.BooleanField('Közzétett', default=False)
    source_url = models.URLField('Eredeti bejegyzés címe', blank=True)
    import_key = models.CharField(max_length=250, unique=True, null=True, blank=True, editable=False)
    class Meta:
        ordering = ['-date', '-pk']
        verbose_name = 'hír'
        verbose_name_plural = 'hírek'
    def __str__(self):
        return self.title
    def save(self, *args, **kwargs):
        self.body = clean_html(self.body)
        super().save(*args, **kwargs)

class Lesson(models.Model):
    DAYS = [(1,'Hétfő'),(2,'Kedd'),(3,'Szerda'),(4,'Csütörtök'),(5,'Péntek')]
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, verbose_name='Osztály')
    day = models.PositiveSmallIntegerField('Nap', choices=DAYS)
    period = models.PositiveSmallIntegerField('Óra sorszáma', validators=[MinValueValidator(1),MaxValueValidator(12)])
    starts = models.TimeField('Kezdés')
    ends = models.TimeField('Befejezés')
    subject = models.CharField('Tantárgy', max_length=160)
    teacher = models.ForeignKey(Teacher, null=True, blank=True, on_delete=models.SET_NULL, verbose_name='Tanár')
    room = models.CharField('Terem', max_length=50, blank=True)
    class Meta:
        ordering = ['day','period']
        verbose_name = 'tanóra'
        verbose_name_plural = 'tanórák'
        constraints = [models.UniqueConstraint(fields=['school_class','day','period'], name='unique_lesson')]
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.starts and self.ends and self.ends <= self.starts:
            raise ValidationError('A befejezésnek a kezdés után kell lennie.')
    def __str__(self):
        return f'{self.school_class} · {self.get_day_display()} {self.period}. · {self.subject}'

class Achievement(models.Model):
    TYPES = [('sport','Sportverseny'),('academic','Tanulmányi verseny'),('professional','Szakmai verseny'),('it','Informatikai verseny'),('other','Egyéb verseny')]
    student = models.CharField('Tanuló neve / csapat neve', max_length=180)
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, verbose_name='Osztály')
    kind = models.CharField('Verseny típusa', max_length=20, choices=TYPES)
    sport = models.CharField('Sportág (sporteredménynél)', max_length=80, blank=True)
    event = models.CharField('Verseny / esemény', max_length=240)
    result = models.CharField('Elért eredmény', max_length=180)
    date = models.DateField('Dátum')
    description = models.TextField('Rövid leírás', blank=True)
    photo = models.ImageField('Fénykép', upload_to=upload_path, validators=[validate_image], blank=True)
    published = models.BooleanField('Közzétett', default=False)
    class Meta:
        ordering = ['-date']
        verbose_name = 'eredmény'
        verbose_name_plural = 'eredmények'
    def __str__(self):
        return f'{self.student} · {self.event}'

class Page(models.Model):
    slug = models.SlugField('Oldal azonosítója', unique=True, choices=[('tortenet','Iskolatörténet'),('epulet','Épület'),('adatvedelem','Adatvédelem'),('impresszum','Impresszum'),('felveteli','Felvételi tudnivalók'),('akadalymentesseg','Akadálymentesség')])
    title = models.CharField('Cím', max_length=180)
    body = models.TextField('Szöveg')
    published = models.BooleanField('Közzétett', default=False)
    class Meta:
        verbose_name = 'tájékoztató oldal'
        verbose_name_plural = 'tájékoztató oldalak'
    def __str__(self):
        return self.title
    def save(self, *args, **kwargs):
        self.body = clean_html(self.body)
        super().save(*args, **kwargs)

class LoginThrottle(models.Model):
    key = models.CharField(max_length=64, unique=True)
    count = models.PositiveIntegerField(default=0)
    since = models.DateTimeField(default=timezone.now)

class Timetable(models.Model):
    """Egy osztály órarendjének önálló, visszakereshető kiadása."""
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, verbose_name='Osztály')
    title = models.CharField('Verzió megnevezése', max_length=180, default='Heti órarend')
    valid_from = models.DateField('Érvényes ettől', default=timezone.localdate)
    original = models.FileField('Eredeti órarend (JPG, PNG vagy PDF)', upload_to=upload_path, validators=[validate_timetable])
    original_name = models.CharField(max_length=255, editable=False)
    data_file = models.FileField('Kereshető adatok (aSc XML vagy CSV)', upload_to=upload_path, blank=True, editable=False)
    published = models.BooleanField('Közzétett', default=False)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-valid_from', '-pk']
        verbose_name = 'órarendkiadás'
        verbose_name_plural = 'feltöltött órarendek'
    @property
    def is_pdf(self):
        return self.original.name.lower().endswith('.pdf')
    def __str__(self):
        return f'{self.school_class} – {self.title} ({self.valid_from})'
    def save(self, *args, **kwargs):
        if self.original and not self.original._committed:
            from pathlib import Path
            self.original_name = Path(self.original.name).name[:255]
        super().save(*args, **kwargs)

class TimetableEntry(models.Model):
    timetable = models.ForeignKey(Timetable, on_delete=models.CASCADE, related_name='entries', verbose_name='Órarendkiadás')
    day = models.PositiveSmallIntegerField('Nap', choices=Lesson.DAYS)
    period = models.PositiveSmallIntegerField('Kezdő óra sorszáma', validators=[MaxValueValidator(20)])
    period_count = models.PositiveSmallIntegerField('Egymást követő órák száma', default=1, validators=[MinValueValidator(1),MaxValueValidator(12)])
    starts = models.TimeField('Kezdés')
    ends = models.TimeField('Befejezés')
    subject = models.CharField('Tantárgy', max_length=160)
    teacher = models.CharField('Tanár(ok), pontosvesszővel elválasztva', max_length=300, blank=True)
    room = models.CharField('Terem', max_length=120, blank=True)
    group = models.CharField('Csoport (üres = egész osztály)', max_length=120, blank=True)
    weeks = models.CharField('Hetek: 1 = minden hét; 10 = A hét; 01 = B hét', max_length=16, default='1')
    class Meta:
        ordering = ['day','period','group','pk']
        verbose_name = 'kereshető tanóra'
        verbose_name_plural = 'kereshető tanórák'
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.starts and self.ends and self.ends <= self.starts:
            raise ValidationError('A befejezésnek a kezdés után kell lennie.')
        if self.weeks and (set(self.weeks) - {'0','1'} or '1' not in self.weeks):
            raise ValidationError('A hétjelölés csak 0 és 1 karaktert tartalmazhat, legalább egy 1-essel.')
        if self.period is not None and self.period_count and self.period + self.period_count > 21:
            raise ValidationError('A tanóra legfeljebb a 20. óráig tarthat.')
    def __str__(self):
        return f'{self.timetable.school_class} – {self.get_day_display()} {self.period}. – {self.subject}'


class ServerOperation(models.Model):
    """Egyetlen vezérlési sor (pk=1); a feltételes UPDATE kizárja a dupla indítást."""
    operation = models.CharField(max_length=10, blank=True, choices=[('restart', 'Újraindítás'), ('update', 'Frissítés')])
    state = models.CharField(max_length=10, default='idle', choices=[
        ('idle', 'Nincs művelet'), ('queued', 'Várakozik'), ('running', 'Folyamatban'),
        ('succeeded', 'Sikeres'), ('failed', 'Sikertelen')])
    requested_by = models.CharField(max_length=150, blank=True)
    requested_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    heartbeat = models.DateTimeField(null=True, blank=True)
    result = models.TextField(blank=True)
