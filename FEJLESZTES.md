# Fejlesztés és csapatmunka

A Django előállítja a HTML-oldalt, ellenőrzi az űrlapot, majd SQLite-ba ment. A CSS és JavaScript közvetlenül szerkeszthető: nincs fordítási/buildlépés. A rendszer alapfunkciói JavaScript nélkül is működnek; a képnéző és a PDF-lapozó JavaScriptet használ.

| Fájl / mappa | Feladat |
|---|---|
| `templates/public/` | Nyilvános oldalak HTML-sablonjai |
| `templates/cms/` | Az egyszerűsített admin sablonjai |
| `static/site.css`, `static/admin.css` | Színek, tipográfia, reszponzív elrendezés |
| `static/site.js`, `static/book.js` | Menü, képnéző, PDF-nézegető |
| `static/admin.js` | Formázható szövegszerkesztő, fájlbedobás |
| `school/models.py` | Adatmezők, kapcsolatok, adatbázisszabályok |
| `school/views.py` | Nyilvános oldalak, szűrők, védett fájlkiszolgálás |
| `school/cms.py`, `forms.py` | Adminműveletek, űrlapok |
| `school/security.py`, `validators.py` | Hitelesítés, korlátozás, feltöltésellenőrzés |
| `school/registry.py` | Adminmenüpontok és modellek összerendelése |
| `school/tests.py` | Működés- és biztonsági tesztek |
| `school/migrations/` | Adatbázisszerkezet verziói |
| `data/school.sqlite3`, `data/uploads/` | Saját tartalom; nincs a forráscsomagban |

## Ötfős csapat

| Felelős | Első feladat |
|---|---|
| Csapatvezető | Backend, összevonások, biztonság, szerver |
| 2. tag | Iskolatörténet, kapcsolat, hivatalos dokumentumok |
| 3. tag | Tablók és osztályképek rendszerezése év/osztály szerint |
| 4. tag | Képzések/tanárok ellenőrzése és feltöltése |
| 5. tag | Mobilos és asztali próbák, hibajegyek |

Mindenki saját Git-ágon, egy feladaton dolgozzon; összevonás előtt a vezető nézze át. A kezdők kis, önálló sablonokat és stílusjavításokat kapjanak. Közös intézményi tartalomszerkesztéshez kijelölt tesztszerver és saját fiókok célszerűek: a Git nem közös adatbázis.

## Design

A CSS elején közös változók vannak. Sötétkék, törtfehér, visszafogott vörös; nagy, olvasható címsorok, egyszerű törzsszöveg. Használjátok a meglévő gomb-, mező- és táblázatstílusokat. Ne legyen oldalanként új színpaletta vagy felesleges kis felirat.

## Ellenőrzés

Windows:

```powershell
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe manage.py test
```

Linuxon `.venv/bin/python` a parancs eleje. Modellmódosítás után előbb `makemigrations`, majd `migrate`; a migrációt is commitoljátok. A `--check --dry-run` csak a hiányzó migrációt jelzi. A mellékelt GitHub Actions Windows/Linux ellenőrzést definiál, de csak GitHubra feltöltve és ott futtatva ad eredményt.

A `requirements.lock.txt` a most tesztelt csomagverziókat rögzíti. A `requirements.txt` a kompatibilitási tartományokat mutatja. Függőségfrissítés után teszteljetek, és frissítsétek a rögzítést is.

## Ismert határok

Nincs kétlépcsős hitelesítés, automatikus mentési ütemezés, jelszó-visszaállító e-mail vagy vírusirtó. A jogosultságkezelés a Django felhasználói/csoportjogaira épül. A képek maximum 60 megapixelesek; rendkívül nagy tablókhoz később csempézett néző fejleszthető. A PDF-újraírás csökkenti az aktív tartalmak kockázatát, de nem teljes körű fájlbiztonsági garancia. A jelenlegi csomag végső Linux-élesítése és terheléses próbája még szükséges.

A korábbi alapcsomag adatmodelljével ez a v2 nem kompatibilis közvetlen SQLite-másolással. Meglévő tartalomnál őrizzétek meg a korábbi verziót és készítsetek külön adatkonverziót; ne futtassatok v2-migrációt a régi adatbázison.


## A 2.1-es változat új fájljai

- `school/timetable_import.py`: aSc XML/CSV validálása, osztály kiválasztása; adatbázis-módosítás nélkül.
- `school/timetables.py`: órarendkiadások, eredeti letöltés, kereső, óraszámok és CSV.
- `Timetable` / `TimetableEntry`: eredeti fájl és külön kereshető órabejegyzések. A régi `Lesson` modell az előző kézi adatokhoz megmarad.
- `school/test_timetables.py`: csoportok, dupla órák, hibás import, jelszóminimum és jogosultságok tesztjei.
- `start-demo.bat`, `start-demo.sh`: külön, helyi bemutatóadatbázis.

A kereshető tanórák tanárnevei az importált kiadás pillanatfelvételei; a Tanárok oldalon szereplő névsor módosítása nem ír át korábbi órarendkiadásokat. Új XML-importhoz új kiadást célszerű készíteni. A demóórarendek a funkciók kipróbálására szolgálnak, nem tanári ütközésektől mentes, órarendkészítővel generált beosztások.
