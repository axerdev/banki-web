# Helyi indítás és tartalomkezelés

## Gyors próba mintaadatokkal

Windows: `start-demo.bat`. Linux: `bash start-demo.sh`. Ezek a `data-demo/` mappába dolgoznak, a szokásos `start` a `data/` mappába. Az adminfiókok is külön adatbázisban vannak: először mindkét környezetben saját fiókot kell létrehozni, ha mindkettőt használod. Az ismételt demóindítás nem készít újabb másolatokat a mintákból és nem írja felül a szerkesztett tartalmat.

## Windows – első indítás

1. Telepíts Python 3.12, 3.13 vagy 3.14 verziót a [python.org](https://www.python.org/downloads/windows/) oldalról. Legyen elérhető a Python Launcher (`py`).
2. ZIP → jobb kattintás → **Az összes kibontása**. Ne a ZIP belsejéből indíts. Példa: `C:\Projektek\banki-web`.
3. A kicsomagolt mappában dupla kattintás: **start.bat**.
4. Az első telepítés néhány perc: Python-csomagok, adatbázis, kezdőtartalom.
5. Hozz létre saját adminfiókot. Legalább 6 karakteres jelszót válassz. Gépelés közben a jelszó nem látszik: ez normális. Gyenge jelszónál ne válaszd a figyelmeztetés átugrását.
6. Nyisd meg: **http://127.0.0.1:8000/**.

Admin: **http://127.0.0.1:8000/intezmeny-kezeles/**. A nyilvános menüben nincs rá link. A saját felhasználóneved/e-mailed és jelszavad kell; nincs közös alapjelszó.

Az indítóablak maradjon nyitva. Leállítás: **Ctrl+C**. Másnap ugyanaz a `start.bat` indul; a tartalom megmarad.

Ha a `py` parancs hiányzik, de a `python --version` működik, terminálból:

```powershell
python -m venv .venv
.venv\Scripts\python.exe scripts\bootstrap.py
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

## Linux – Ubuntu / Debian / Linux Mint

Egyszer szükséges:

```bash
sudo apt update
sudo apt install python3 python3-venv
python3 --version
```

Python 3.12 vagy újabb ajánlott. Bontsd ki a ZIP-et. A projekt mappájában nyiss terminált:

```bash
bash start.sh
```

Hozz létre saját adminfiókot; ugyanazok a helyi címek használhatók, mint Windowson. A napi indításhoz nem kell `sudo`. Leállítás: Ctrl+C.

## Bemutatóadatok és tesztek

A mintákhoz használj külön, frissen kibontott példányt. Első indítás után állítsd le, és a projekt mappájában futtasd:

Windows:

```powershell
.venv\Scripts\python.exe manage.py seed_demo
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Linuxon a parancs eleje `.venv/bin/python`. A minták címében **DEMO** szerepel: próbatabló, háromoldalas könyv, órarend és hírek. Nincsenek kitalált adatok valódi tanulóként feltüntetve. Éles oldalhoz külön, bemutatóadatok nélküli adatbázis kell.

Az automatikus ellenőrzés nem módosítja saját tartalmaidat:

```powershell
.venv\Scripts\python.exe manage.py test
```

## Admin – mindennapos használat

**Hírek:** cím, kategória, dátum, bevezető, formázott szöveg. Van félkövér, dőlt, címsor, felsorolás és link. Borítóképet feltölthetsz vagy választhatsz a galériából. A cikkhez több galériaképet is kijelölhetsz Ctrl/Cmd segítségével. **Mentés piszkozatként** elrejti, **Közzététel** publikálja; jövőbeli időpontig rejtett marad. Nincs automatikus háttérmentés.

**Tablók:** osztály, ballagás éve, kép, közzététel jelölő. Nyilvánosan év/osztály szerint kereshető. +/−, görgő, húzás, érintéses nagyítás; nyilakkal mozgatható, Esc bezárja. Az olvashatósághoz jó felbontású eredeti kép kell.

**Osztályok:** előbb tanévet, tanárt és képzést vegyél fel, majd osztályt, létszámot és osztályképet. Minden tanév külön rekord. **Órarend:** az **Órarendek feltöltése** menüpontban eredeti JPG/PNG/PDF + opcionális aSc XML/CSV. Részletes útmutató: [ORARENDEK.md](ORARENDEK.md). A korábbi kézi órarendek megmaradnak; új feltöltött kiadás esetén az jelenik meg.

**Tanárok:** a táblázatban közvetlenül átírható név, tantárgyak és közzététel; utána **Mentés**. **Eredmények:** tanuló/csapat, osztály, versenytípus, dátum, eredmény, opcionális sportág, leírás és fénykép.

**Galéria:** album, leírás, képek, közzététel. A **Több kép feltöltése** legfeljebb 20 képet, összesen 80 MB-ot fogad. Képenként JPG/PNG, legfeljebb 20 MB és 60 megapixel. A nyilvánosan kiszolgált képből a rendszer eltávolítja a metaadatokat, és JPEG-et készít.

A galéria közzétételi jelölője önállóan nyilvánossá teszi a képet. Jelölő nélkül is láthatóvá válik, ha közzétett hír borítóképe vagy cikkgalériájának része. Ha kizárólag piszkozathoz tartozik, kijelentkezve a fájlcím sem érhető el.

**Könyv:** cím, PDF, közzététel. Egyszerre egy könyv lehet közzétett; frissítéshez a meglévőt szerkeszd. Maximum 50 MB, 400 oldal, jelszó nélkül. Lapozás, oldalszám, nagyítás, teljes képernyő és letöltés használható. Szövegréteges PDF-nél az oldal szövege külön megnyitható; automatikus OCR nincs. A szerver a kiszolgált PDF-ből eltávolítja a dokumentumműveleteket és annotációkat; a PDF belső linkjei elveszhetnek. Az eredetit őrizzétek meg.

**Dokumentumok:** jóváhagyott iskolai PDF-ek feltöltése. **Tájékoztató oldalak:** történet, épület, felvételi, impresszum, adatvédelem és akadálymentesség. Ezek intézményi jóváhagyást igénylő tartalmak; a kezdőszöveg helyőrző.

A törlés előtt külön megerősítő oldal jelenik meg. Nincs lomtár; visszaállításhoz mentés kell. Osztály törlésével az órái törlődnek; kapcsolódó eredmény esetén a rendszer megakadályozza a törlést.

## Szerkesztők és jogosultságok

Az első fiók rendszergazda. Új felhasználó a rejtett admin **/rendszer/** aloldalán hozható létre a Felhasználók között. Szerkesztőnek az **Aktív** és **Személyzeti státusz** jelölő, valamint a megfelelő `school` megtekintési/hozzáadási/módosítási/törlési jogosultság szükséges. A jelszót a fiók tulajdonosa válassza; ne legyen mindenki rendszergazda. Kétlépcsős hitelesítés jelenleg nincs.

Elfelejtett jelszó a saját gép termináljából: `.venv\Scripts\python.exe manage.py changepassword FELHASZNALONEV` (Linuxon `.venv/bin/python`). Öt hibás belépés után 15 perces korlátozás van.

## Korábbi WordPress-hírek

Az iskola WordPressében **Eszközök → Exportálás → Összes tartalom**. A régi szerverről a **wp-content/uploads** mappát is kérjétek el; az XML nem tartalmazza a képfájlokat. Helyi import:

```powershell
.venv\Scripts\python.exe manage.py import_wordpress "C:\Atvetel\export.xml" --uploads "C:\Atvetel\uploads"
```

Linuxon ugyanez `.venv/bin/python` kezdetű paranccsal és Linux-útvonalakkal. Az import alapból piszkozatokat készít. Az ismételt futtatás kihagyja a már meglévő WordPress-azonosítókat. Képeket csak az átadott mappából olvas; a régi plugineket, űrlapokat és videóbeágyazásokat nem másolja. Import után ellenőrizzétek a formázást, a képeket és a közzétételi állapotot. A teljes régi archívum átvétele még nem történt meg.

## Mentés és gyakori hibák

Állítsd le a helyi oldalt, majd:

```powershell
.venv\Scripts\python.exe manage.py backup_school --output ..\banki-mentesek
```

A mentésben `school.sqlite3` és `uploads/` van. Azonos v2-verzió friss telepítésén, leállítva, a projekt `data/` mappájába állíthatók vissza; előbb annak állapotáról is készíts mentést. A `.venv` mappát ne másold Windows és Linux között.

| Hiba | Megoldás |
|---|---|
| `py` nem található | Python Launcher telepítése, új terminál; vagy a fenti kézi Python-indítás. |
| Linuxon nincs venv/ensurepip | `sudo apt install python3-venv`. |
| Csomagletöltés megakad | Internet/proxy ellenőrzése, majd indító újrafuttatása. |
| Port foglalt | A másik futó példányt Ctrl+C-vel állítsd le; vagy `runserver 127.0.0.1:8001`. |
| Oldal nem érhető el | Indítóablak legyen nyitva; helyben **http**, nem https. |
| Változás nem látszik | Közzététel/dátum ellenőrzése, majd Ctrl+F5. |
| PDF-hiba | Jelszó nélküli, olvasható, legfeljebb 400 oldalas PDF. |
