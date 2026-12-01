# Bánki Donát – iskolai weboldal, 2.1. változat

Magyar honlap, saját adminfelület és egyszerű Python-backend. Django 5.2 + SQLite + HTML/CSS/JavaScript. Windowsra és Linuxra készült; nem kell Node.js, Docker vagy külön adatbázis-szerver.

## Kipróbálás példaadatokkal

- **Windows:** dupla kattintás a `start-demo.bat` fájlra.
- **Linux:** `bash start-demo.sh`.
- Ez külön `data-demo` adatbázisban hoz létre 8 osztályt, 8 tanárt, 4 hírt, 8 versenyeredményt, 8 órarendet (256 kereshető bejegyzést, csoportbontással), 4 tablót és egy háromoldalas könyvet. Minden személyes/ismereti minta DEMO jelölésű. A képek helyőrző tesztábrák.
- Az adminfiókot első indításkor te adod meg. Jelszóminimum: **6 karakter**, admin- és egyéb fiókoknál egyaránt; a többi Django-jelszóellenőrzés megmarad.

Órarendfeltöltés és aSc XML/CSV import: **[ORARENDEK.md](ORARENDEK.md)**.

## Kezdés

- **Windows:** bontsd ki az egész ZIP-et, majd dupla kattintás a `start.bat` fájlra.
- **Linux:** a kicsomagolt projekt mappájában `bash start.sh`.
- Az első indításhoz Python 3.12–3.14 és internet szükséges. Saját adminfiókot kér; nincs alapjelszó.
- Weboldal: `http://127.0.0.1:8000/`
- Helyi admin: `http://127.0.0.1:8000/intezmeny-kezeles/`

Részletes, kezdőbarát lépések: **[UTMUTATO.md](UTMUTATO.md)**. Nyilvános Linux-szerverhez: **[LINUX-PUBLIKALAS.md](LINUX-PUBLIKALAS.md)**. Csapatmunkához: **[FEJLESZTES.md](FEJLESZTES.md)**.

## Elkészült

Külön nyilvános oldalak, kereshető tablóarchívum nagyítással és mozgatással, lapozható jubileumi PDF, hírek formázható szerkesztővel és képgalériával, osztályképek, órarend, tanári névsor, sport- és versenyeredmények, képzések, dokumentumok és szerkeszthető tájékoztatók. Az adminban több kép feltölthető egyszerre; a tanári táblázat soronként szerkeszthető.

A jelszavas belépés munkamenetet, CSRF-védelmet és próbálkozáskorlátot használ. A rejtett admincím mellett minden módosítást a szerver is ellenőriz. A feltöltéseket adatbázisrekord alapján szolgálja ki; nincs könyvtárlistázás vagy nyilvános projektmappa.

A normál indítás az iskola nyilvános híreiből, képzéseiből és oktatói névsorából tölti fel az oldalt. A Diákok menü tanévválasztójában a 2025/2026-os archívumhoz 25 eredeti osztálykép tartozik. A 2026/2027-es osztályok az adott tanév beszámolóiban azonosított osztályok. A fotókat a saját szerver szolgálja ki.

Meglévő telepítésnél a frissített kód átvétele után az oldal saját virtuális környezetében és adatbázis-beállításaival futtasd a `python manage.py seed_content` parancsot. A normál indítószkriptek és a Docker-indítás ezt automatikusan elvégzik. A tartalmak forrásai a [SOURCES.md](SOURCES.md) fájlban találhatók.

## Még az iskola tölti ki

Az iskola az adminfelületen bővítheti a tanévek osztálylistáját, feltöltheti az órarendeket, tablókat, a jubileumi könyvet és a jóváhagyott jogi tájékoztatókat. További régi hírek importálásához a WordPress XML-exportja és a régi feltöltések mappája használható.

A november 25-i **v2 ZIP-ről ez normál frissítés**: előbb készíts mentést, majd a kódot cseréld; a `data/`, `data-demo/`, `.env` és `.local-secret` maradjon meg. A `start` automatikusan futtatja az új migrációt. Demóhoz továbbra is a `start-demo` indítót használd, mert másik adatbázisba dolgozik.

A jóval korábbi `Iskola-Web-Django-Alap.zip` csomaghoz képest ez önálló 2. változat, eltérő adatmodellel. A korábbi csomag SQLite-adatbázisát ne másold bele. Ha abba már vittetek fel saját tartalmat, őrizzétek meg a teljes korábbi mappát; annak átvételéhez külön adatkonverzió kell. Új telepítéshez a ZIP teljes tartalmát külön mappába bontsd ki.

Az ellenőrzések pontos köre: [VALIDATION.md](VALIDATION.md). Tartalmi források: [SOURCES.md](SOURCES.md).
