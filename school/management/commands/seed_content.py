from django.core.management.base import BaseCommand
from django.utils import timezone
from school.models import Page, SchoolYear, Program, Post, GalleryImage
import json
from django.db import transaction
from school.bankis_content import load_bankis
from school.validators import clean_html
from django.conf import settings
from django.core.files.base import ContentFile

class Command(BaseCommand):
    help = 'Hiányzó kezdő tartalmak létrehozása; meglévő adatot nem ír felül.'
    def add_arguments(self, parser):
        parser.add_argument('--demo-base', action='store_true', help='A bemutató eredeti kezdőadatai.')

    @transaction.atomic
    def handle(self,*args,**options):
        content = None
        if not options['demo_base']:
            source = settings.BASE_DIR / 'assets' / 'school' / 'bankis.json'
            content = json.loads(source.read_text(encoding='utf-8'))
        today=timezone.localdate(); start=today.year if today.month>=9 else today.year-1
        SchoolYear.objects.get_or_create(name=f'{start}/{start+1}')
        pages=[
            ('akadalymentesseg','Akadálymentesség','<p>A felület billentyűzettel használható navigációt, látható fókuszjelzéseket és feliratozott űrlapokat tartalmaz. A feltöltött képek és PDF-ek hozzáférhetősége az eredeti anyag minőségétől függ.</p><p>A szkennelt könyvekhez érdemes szövegréteges PDF-et feltölteni. Hozzáférési nehézség esetén keresd a titkárságot.</p><p>Az intézmény végleges akadálymentességi nyilatkozata még nincs feltöltve.</p>',True),
            ('tortenet','Iskolánk története','<p>A Bánki Donát Intézményegység Ajkán, a Bródy Imre utca 2. szám alatt működik.</p><p>Az iskola története 1949-ben kezdődött. Az első négy tanulócsoport délutánonként az általános iskola épületében tanult. Az 1953/1954-es tanévben önálló épületet kapott; a tizenkét tantermes új épületet 1970. december 22-én adták át. A 2008/2009-es tanévben az iskola hatvanéves fennállását ünnepelte. A részletes történet a korábbi bankis.hu iskolatörténeti oldalán olvasható.</p>',True),
            ('epulet','Az iskola épülete','<p>Iskolánk címe: 8400 Ajka, Bródy Imre utca 2.</p><p>Az épületet, tantermeket és műhelyeket a képgalériában mutatjuk be.</p><p><a href="/galeria/">Iskolai képgaléria</a></p>',True),
            ('impresszum','Impresszum és kapcsolat','<h2>Intézmény</h2><p>Ajkai Gimnázium, Technikum, Szakképző Iskola, Általános Iskola, Sportiskola és Kollégium – Bánki Donát Intézményegység</p><p>8400 Ajka, Bródy Imre utca 2.<br>Telefon: +36 88 508 200<br>E-mail: titkar@ajkaiszik.hu</p><h2>Üzemeltetési adatok</h2><p>Az oldal fejlesztési változat. A felelős kiadó, az üzemeltető és a tárhelyszolgáltató adatait az intézmény az éles indulás előtt véglegesíti.</p>',True),
            ('adatvedelem','Adatvédelmi tájékoztató','<p>Ez a fejlesztési változat még nem tartalmaz az intézmény által jóváhagyott adatkezelési tájékoztatót.</p><p>A látogatói felület nem használ analitikai vagy reklámkövető szolgáltatást. A bejelentkezéshez munkamenet- és biztonsági sütik szükségesek.</p><p>Az intézménynek az indulás előtt véglegesítenie kell az adatkezelő és az adatvédelmi kapcsolattartó adatait, az adatkezelések célját, jogalapját, megőrzési idejét, az érintetti jogokat és az igényérvényesítés módját.</p>',True),
            ('felveteli','Felvételi tudnivalók','<p>Az aktuális tanévre szóló képzési kínálat és jelentkezési határidők intézményi ellenőrzés alatt állnak.</p><p>További tájékoztatás: titkar@ajkaiszik.hu, +36 88 508 200.</p>',True)]
        for slug,title,body,published in pages:
            new_body = content['pages'].get(slug, body) if content else body
            page, created = Page.objects.get_or_create(slug=slug,defaults={'title':title,'body':new_body,'published':published})
            if not created and new_body != body:
                Page.objects.filter(pk=page.pk, title=title, body=clean_html(body), published=published).update(body=clean_html(new_body))
        # A korábbi tájékoztató alapján előkészített piszkozatok; nem állítjuk, hogy a jelenlegi kínálat.
        old_programs = {}
        for name,kind,duration,description in [
            ('Általános gimnáziumi képzés','Gimnázium','4 év','Általános műveltséget és érettségire felkészítést nyújtó képzési forma. Az aktuális felvételi feltételeket közzététel előtt ellenőrizni kell.'),
            ('Informatikai rendszer- és alkalmazás-üzemeltető technikus','Technikum','5 év','Az informatikai eszközök, hálózatok és alkalmazások működtetésével foglalkozó technikusi irány. Az aktuális indulást, tagozatkódot és feltételeket az intézmény tölti ki.'),
            ('Gépi- és CNC-forgácsoló','Szakképző iskola','3 év','A megmunkálás és gépkezelés gyakorlati alapjait oktató szakma. Az aktuális indulást és felvételi feltételeket az intézmény ellenőrzi.')]:
            defaults = {'kind':kind, 'duration':duration, 'description':description, 'published':False, 'code':''}
            old_programs[name] = defaults
            if not content:
                Program.objects.get_or_create(name=name, defaults=defaults)
        for number,album,label in [(1,'building','A Bánki Donát Intézményegység'),(2,'life','Bánkis pillanatok'),(3,'rooms','Iskolai környezet')]:
            source=settings.BASE_DIR/'assets/school'/f'{number}.jpg'
            if source.is_file() and not GalleryImage.objects.filter(name=label).exists():
                GalleryImage.objects.create(name=label,album=album,image=ContentFile(source.read_bytes(),name='school.jpg'),published=True)
        if content:
            load_bankis(content, old_programs)
        self.stdout.write(self.style.SUCCESS('Kezdő tartalmak betöltve.'))
