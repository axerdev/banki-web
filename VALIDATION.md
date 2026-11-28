# Ellenőrzési jegyzőkönyv

2026. november 26. – a csomagban lévő v2.1-változat.

## Sikeresen lefutott

- Windows, Python 3.14: új virtuális környezet és a `requirements.lock.txt` szerinti csomagok telepítése.
- **31 Django-teszt:** nyilvános/admin oldalak, jogosultságok, CSRF, belépési korlát, piszkozat/jövőbeli hír, HTML-tisztítás, képellenőrzés, több kép feltöltése, tanári sor szerkesztése, szűrés, műveletnapló, törlés/kijelentkezés HTTP-módszere, import duplikációvédelme, PDF-ellenőrzés és dokumentumok láthatósága.
- Piszkozat galériaképe elérhetetlen; a hír publikálásakor elérhetővé válik, visszavonáskor ismét elérhetetlen.
- Valódi fájlalapú SQLite-mentés, ZIP megnyitása és visszaállított adatbázisrekord ellenőrzése. A Windows-fájlzárolási hiba javítva.
- `manage.py check`: hiba nélkül. Migrációellenőrzés: nincs hiányzó migráció.
- JavaScript szintaxisellenőrzés: `site.js`, `admin.js`, `book.js`.
- PDF.js 6.5.438 letöltése és npm SHA-512 integritásellenőrzése; mellékelve a worker, CMap, betűkészlet-, WASM- és licencfájlok.
- Tiszta ideiglenes adatbázis, `DEBUG=0`, külső konfiguráció, migrálás és kezdőtartalom-betöltés.
- Helyi Waitress HTTP-próba éles Django-beállításokkal, megbízható proxyfejlécekkel: nyilvános oldalak és adminbelépő 200; CSS és PDF.js modul/worker 200, megfelelő JavaScript MIME-típussal.
- Privát útvonalak (`/data/school.sqlite3`, `/uploads/`, `/.env`) 404.
- A tiszta telepítés mentése tartalmazta az adatbázist és mindhárom iskolai alapfotót.

## A 2.1-es módosítások ellenőrzése

- A főoldal dokumentum szerinti szekciósorrendje és négy híre, új bemutatkozó és kapcsolatoldal HTTP-válasza.
- 6 karakteres jelszó elfogadása és 5 karakteres elutasítása admin- és normál jelszóűrlapokon.
- Demóadatok kétszeri betöltése duplikáció nélkül: 8 osztályórarend és 256 kereshető bejegyzés.
- Saját aSc XML/CSV tesztminták: külön osztályok, párhuzamos csoportok, dupla órák, kezdés/végzés, heti ciklus.
- Hibás/ismétlődő/hiányos XML, DTD/külső entitás és hibás CSV elutasítása. Sikertelen import nem írja felül a meglévő kiadást.
- Eredeti képfájl és PDF byte-pontos visszaadása; külön PDF-előnézet olvashatósága. A letöltés szigorú sandbox CSP-t kap.
- Csak az aktuális közzétett kiadás kerül a statisztikába, piszkozat és jövőbeli kiadás kizárva; csoporttanóra és foglalt órarendi hely megkülönböztetve.
- Keresés, heti ciklus és CSV-letöltés, képletnek látszó értékek semlegesítése.
- Importjogok és CSRF; eredeti XML nem nyilvános. Meglévő fájlok validálásakor Windows-fájlkezelő lezárása javítva.
- Helyi `data-demo` adatbázis létrehozása és feltöltése, új migráció alkalmazása. A ZIP nem tartalmaz adatbázist vagy jelszót.
- Tiszta éles konfigurációjú helyi Waitress HTTP-próba és mentés újra sikeres.

A saját XML-minta alapján tesztelt parserhez az iskola valódi aSc XML-exportja még hiányzik. A JPG-minta csak a vizuális elrendezést mutatja. Nincs OCR-felismerés, és nincs ellenőrizetlen kép → statisztika átalakítás.

## Tudatosan meghagyott figyelmeztetések

A `check --deploy` két HSTS-figyelmeztetést adott: `security.W005` és `security.W021`. Az aldomainre kiterjesztés és a böngészői preload nincs bekapcsolva; ezek intézményi domain-szintű döntések. Az alkalmazás éles módban HTTPS-re irányít és Secure sütiket használ.

A mentési egységteszt ideiglenesen külön SQLite-fájlra állítja a parancs adatbázis-beállítását; erre Django tesztfigyelmeztetést ad, a mentés és visszaellenőrzése sikeres.

## Ami még nem igazolt

Ez nem független biztonsági audit. A végső v2.1-csomag teljes böngészős/mobilos interakciótesztje, a PDF tényleges böngészői lapozása és a terheléses próba nincs lezárva. A korábbi változat böngészős ellenőrzése nem helyettesíti ezeket. A kézi próba lépései az UTMUTATO.md fájlban vannak.

A végső v2.1-t ebben a munkakörnyezetben Windowson futtattuk. A Linux Caddy/systemd konfigurációt valódi Linux-szerveren még ellenőrizni kell. A GitHub Actions Windows/Linux mátrix mellékelve van, de távoli futás még nem történt.

Nincs telepítés az iskola szerverére, domainátállítás vagy végleges intézményi tartalomjóváhagyás. A teljes régi hírarchívumhoz XML és képfájlok, a végleges tartalomhoz valódi tablók, könyv, órarendek és jóváhagyott tájékoztatók szükségesek.

## Osztályoldal-elrendezés frissítése – 2026. november 26.

Az osztály adatlapja széles képernyőn két oszlopos: balra adatok és eredményhivatkozások, jobbra teljes képarányt megőrző, nagyítható kép. Az órarend gomb a cím mellett szerepel. Mobilon a gomb és az adatok megelőzik a képet. Az oldal maximumszélessége 1440 px, a kép előnézeti magassága korlátozott. A nyilvános oldalak Django-választesztje sikeres; böngészős vizuális ellenőrzés nem történt.

## Arculati frissítés – 2026. november 26.

A feltöltött PNG-logó változtatás nélkül a `static/banki-logo.png` fájlba került; a nyilvános és adminfejléc képként használja. Mélykék/arany kiemelések, hangsúlyos osztályfejléc, adatpanel, eredménygombok és közös aloldali cím-, szűrő-, táblázat- és kártyastílusok készültek. A tartalmi szövegek változatlanok. A nyilvános oldalak betöltési tesztje sikeres. Böngészős/mobilos vizuális ellenőrzés ebben a környezetben továbbra sem történt.
