"""Idempotens mintaadatok: meglévő szöveget és felhasználót nem ír felül."""

from datetime import timedelta
from pathlib import Path
from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from school.models import (
    SiteSettings,
    InfoPage,
    Post,
    PostImage,
    Album,
    AlbumImage,
    Teacher,
    Program,
    Event,
)


class Command(BaseCommand):
    help = "Szerkeszthető, egyértelműen jelölt mintaadatok létrehozása. Nincs automatikus adminfiók."

    @transaction.atomic
    def handle(self, **options):
        SiteSettings.objects.get_or_create(
            pk=1,
            defaults={
                "history": "<p>Vannak helyek, amelyek nemcsak a tudásról szólnak, hanem azokról is, akikkel együtt szerezzük meg. A Tér egy ilyen iskola lehetne.</p><p>Ez a történet még a tiétekre vár. Írjátok ide az alapítás évét, a fontos fordulópontokat, a hagyományokat és azokat az embereket, akik formálták az intézményt.</p>",
                "building_text": "<p>Fényes tantermek, közös terek és hely az új ötleteknek. Itt mutathatjátok be az iskola épületét, szaktantermeit, könyvtárát, sportolási lehetőségeit és akadálymentes megközelítését.</p>",
                "announcement": "Új fejezet előtt? Ismerd meg a képzéseinket.",
                "admission_intro": "Minden jó történet egy kérdéssel kezdődik. Miben vagy jó? Mi érdekel igazán? Fedezd fel a lehetőségeidet, és találd meg a saját irányodat.",
                "current_intro": "Órarendek, ismerős arcok és a legfontosabb tudnivalók. Minden, amire egy iskolai héten szükséged lehet.",
                "alumni_intro": "Egy tabló, egy régi osztálykép, egy ismerős név. Nézz vissza azokra az évekre, amelyek összekötnek bennünket.",
                "address": "1234 Mintaváros, Iskola utca 1. (mintacím)",
                "email": "titkarsag@example.com",
                "office_hours": "Hétfő–péntek 8:00–15:00 · minta",
            },
        )
        posts = [
            (
                "otletekbol-kozos-elmeny",
                "Ötletekből közös élmény: ilyen volt a projektnap",
                "Egy nap, amikor a kérdésekből tervek, a tervekből pedig működő alkotások születtek. Nézz be a műhelyekbe!",
                "iskolai-elet",
                1,
                True,
            ),
            (
                "nyitott-ajtok-uj-lehetosegek",
                "Nyitott ajtók, új lehetőségek",
                "Ismerd meg a képzéseket, nézz körül az épületben, és találkozz azokkal, akiktől majd tanulhatsz.",
                "felveteli",
                3,
                False,
            ),
            (
                "kozos-siker",
                "Amikor a közös munka eredményt hoz",
                "Felkészülés, kitartás és egy csapat, amelyre mindig lehet számítani. Így születnek a közös sikerek.",
                "eredmenyek",
                6,
                False,
            ),
            (
                "iskolai-tudnivalok",
                "Minden fontos tudnivaló egy helyen",
                "Órarendek, tantestület és letölthető dokumentumok: összegyűjtöttük, amit érdemes kéznél tartani.",
                "kozerdeku",
                8,
                False,
            ),
            (
                "konyvek-kozott",
                "Egy csendes sarok, ezer új világ",
                "Egy könyv, egy beszélgetés, egy új nézőpont. A könyvtár a találkozások tere is.",
                "iskolai-elet",
                12,
                False,
            ),
            (
                "alkoto-delutan",
                "Hely az ötleteknek: alkotó délután",
                "Kipróbálni valami újat, együtt gondolkodni, és közben felfedezni a saját hangunkat.",
                "iskolai-elet",
                15,
                False,
            ),
        ]
        for slug, title, excerpt, category, days, featured in posts:
            post, created = Post.objects.get_or_create(
                slug=slug,
                defaults={
                    "title": title,
                    "excerpt": excerpt,
                    "category": category,
                    "body": "<p><strong>Ez egy szerkeszthető mintabejegyzés.</strong> A cím, a bevezető, a szöveg és a képek az adminfelületen cserélhetők.</p><h2>A történet itt kezdődik</h2><p>Ide kerül az esemény részletes leírása. Mit csináltak a diákok? Mi volt a nap legfontosabb pillanata? A rövid bekezdések és a világos alcímek könnyen olvashatóvá teszik a beszámolót.</p><blockquote>A jó történetekben mindig van valami közös.</blockquote><h2>Amit érdemes tudni</h2><ul><li>Az időpontokat és helyszíneket ellenőrizzétek közzététel előtt.</li><li>A képekhez adjatok rövid, érthető képaláírást.</li><li>A személyes adatok és fotók nyilvánosságát az iskola kezelje jóváhagyott eljárás szerint.</li></ul>",
                    "status": "published",
                    "featured": featured,
                    "published_at": timezone.now() - timedelta(days=days),
                },
            )
            asset = (
                settings.BASE_DIR
                / "static"
                / "demo"
                / ("campus.webp" if category == "felveteli" else "workshop.webp")
            )
            if created and asset.exists():
                with asset.open("rb") as f:
                    post.cover.save(asset.name, File(f), save=False)
                post.cover_alt = (
                    "Szemléltető grafika; az iskola saját fényképére cserélhető"
                )
                post.save()
                if featured:
                    with asset.open("rb") as f:
                        PostImage.objects.create(
                            post=post,
                            image=File(f, name=asset.name),
                            caption="Kreatív műhely – mintaillusztráció",
                        )
        for i, (title, slug, intro) in enumerate(
            [
                (
                    "Általános gimnáziumi képzés",
                    "altalanos",
                    "Biztos alapok, széles látókör és idő arra, hogy megtaláld, mi érdekel igazán.",
                ),
                (
                    "Emelt szintű angol nyelv",
                    "angol",
                    "Nyelvtudás, amely kapukat nyit. Kommunikáció, kultúra és új nézőpontok.",
                ),
                (
                    "Digitális kultúra és informatika",
                    "informatika",
                    "Alkotás a digitális térben. Logikus gondolkodás, programozás és saját projektek.",
                ),
            ]
        ):
            Program.objects.get_or_create(
                slug=slug,
                defaults={
                    "title": title,
                    "code": f"000{i+1}",
                    "intro": intro,
                    "order": i,
                    "body": "<p><strong>Minta képzési leírás, nem hivatalos felvételi ajánlat.</strong> Ezt cseréljétek a tényleges tanulmányi terület ismertetőjére.</p><h2>Kinek ajánljuk?</h2><p>Írjátok le, milyen érdeklődésű diákoknak szól a képzés.</p><h2>Mit fogsz tanulni?</h2><ul><li>Kiemelt tantárgyak és óraszámok.</li><li>Projektek, szakkörök és választható programok.</li><li>Továbbtanulási lehetőségek.</li></ul><h2>Jelentkezés és követelmények</h2><p>Ide kerül a hiteles tagozatkód, a felvételi követelmény, a pontszámítás és az aktuális hivatalos tájékoztató hivatkozása.</p>",
                    "published": True,
                },
            )
        for index, (name, subjects, role) in enumerate(
            [
                ("Minta Anna", "magyar nyelv és irodalom", "9. A osztályfőnöke"),
                ("Minta Balázs", "matematika, fizika", "Munkaközösség-vezető"),
                ("Minta Eszter", "angol nyelv", "10. A osztályfőnöke"),
                ("Minta Dániel", "digitális kultúra", "Iskolai projektek"),
                ("Minta Júlia", "történelem", ""),
                ("Minta Márton", "testnevelés", ""),
            ]
        ):
            Teacher.objects.get_or_create(
                name=name, defaults={"subjects": subjects, "role": role, "order": index}
            )
        for slug, title, kind, year, asset_name in [
            ("tablo-2025-a", "12. A · egy közös fejezet", "tablo", 2025, "album.webp"),
            ("tablo-2024-b", "12. B · emlékek a falon", "tablo", 2024, "album.webp"),
            ("tablo-2023-a", "12. A · ismerős arcok", "tablo", 2023, "album.webp"),
            ("osztaly-9a", "9. A osztály", "class", timezone.now().year, "album.webp"),
            (
                "osztaly-10a",
                "10. A osztály",
                "class",
                timezone.now().year,
                "album.webp",
            ),
            (
                "epulet",
                "Az iskola épülete",
                "building",
                timezone.now().year,
                "campus.webp",
            ),
            (
                "alkototer",
                "Tantermek és műhelyek",
                "building",
                timezone.now().year,
                "workshop.webp",
            ),
        ]:
            album, created = Album.objects.get_or_create(
                slug=slug,
                defaults={
                    "title": title,
                    "year": year,
                    "kind": kind,
                    "description": "Szemléltető album. A grafikát saját, közzétételre jóváhagyott fényképre cserélhetitek.",
                    "published": True,
                },
            )
            asset = settings.BASE_DIR / "static" / "demo" / asset_name
            if created and asset.exists():
                with asset.open("rb") as f:
                    AlbumImage.objects.create(
                        album=album,
                        image=File(f, name=asset.name),
                        caption=f"{title} – mintaillusztráció",
                    )
        for n, (title, offset, detail) in enumerate(
            [
                ("Nyílt nap · mintaesemény", 14, "09:00–13:00 · az iskola épülete"),
                ("Közös alkotónap · mintaesemény", 25, "14:00–17:00 · műhelyek"),
                ("Felvételi tájékoztató · mintaesemény", 40, "17:00 · díszterem"),
            ]
        ):
            Event.objects.get_or_create(
                title=title,
                defaults={
                    "date": timezone.localdate() + timedelta(days=offset),
                    "detail": detail,
                    "order": n,
                    "published": True,
                },
            )
        pages = [
            (
                "adatvedelem",
                "Adatvédelmi tájékoztató",
                "<h2>Kitöltendő vázlat</h2><p>Ez a szöveg nem kész adatvédelmi tájékoztató. Az intézmény saját adatkezeléséhez szükséges végleges szöveg helye.</p><ul><li>Adatkezelő neve, címe és elérhetősége: [KITÖLTENDŐ]</li><li>Adatvédelmi kapcsolattartó: [KITÖLTENDŐ]</li><li>A weboldal adatkezelései, céljai, jogalapjai és megőrzési ideje: [KITÖLTENDŐ]</li><li>Tárhelyszolgáltató, adatfeldolgozók, érintetti jogok és jogorvoslat: [KITÖLTENDŐ]</li><li>Diákfotók, tablók és közlemények közzétételének intézményi szabályai: [KITÖLTENDŐ]</li></ul><h2>Technikai kiindulás</h2><p>A kezdőprojekt nem tölt be külső analitikát, reklámot, betűkészletet vagy videóbeágyazást. A szerkesztőségi belépés munkamenet- és CSRF-sütiket használ. A végleges tájékoztatót a ténylegesen bekapcsolt szolgáltatásokhoz kell igazítani.</p>",
            ),
            (
                "impresszum",
                "Impresszum",
                "<p><strong>Kitöltendő intézményi adatok.</strong></p><ul><li>Intézmény teljes neve és székhelye: [KITÖLTENDŐ]</li><li>OM-azonosító és fenntartó: [KITÖLTENDŐ]</li><li>Kapcsolattartási adatok: [KITÖLTENDŐ]</li><li>Tárhelyszolgáltató és honlapfelelős: [KITÖLTENDŐ]</li></ul>",
            ),
            (
                "akadalymentesseg",
                "Akadálymentesség",
                "<p>Ez a nyilatkozat helye; nem megfelelőségi igazolás.</p><p>A sablon billentyűzettel kezelhető navigációt, látható fókuszjelzést, képleírásokat és csökkentett mozgásra reagáló megjelenést tartalmaz. A végleges tartalom és a PDF-ek akadálymentességét külön ellenőrizni kell.</p><p>Ismert korlátozások, felmérés dátuma és visszajelzési csatorna: [KITÖLTENDŐ].</p>",
            ),
            (
                "kozerdeku",
                "Közérdekű adatok",
                "<h2>Nyilvános intézményi dokumentumok</h2><p>Itt helyezhetők el a közzétételi lista, a pedagógiai program, az SZMSZ, a házirend és más intézményi tájékoztatók hivatkozásai. Az intézmény pontos kötelezettségeihez igazított, ellenőrzött tartalommal töltsétek fel.</p><p>Intézményi felelős és frissítés rendje: [KITÖLTENDŐ].</p>",
            ),
        ]
        for n, (slug, title, body) in enumerate(pages):
            InfoPage.objects.get_or_create(
                slug=slug,
                defaults={"title": title, "body": body, "published": True, "order": n},
            )
        self.stdout.write(
            self.style.SUCCESS(
                "Mintaadatok elkészültek. Meglévő tartalom változatlan. Minden minta cserélendő élesítés előtt."
            )
        )
