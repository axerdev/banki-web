# Órarendek feltöltése, keresése és statisztikái

## Mit őrzünk meg?

A feltöltött aSc-nyomat eredeti elrendezését: felül az órák, oldalt a napok, az eredeti összevont cellák, csoportbontások és rövidítések. Egy osztályhoz JPG, PNG vagy PDF tölthető fel. A kép nagyítható és mozgatható; a PDF lapozható és nagyítható.

Az **Eredeti fájl letöltése** gomb az eredeti fájl byte-jait adja vissza, az eredeti fájlnévvel. A böngészős előnézet külön, biztonságosan újrakódolt kép/PDF: a kép metaadatai, illetve a PDF-műveletek és annotációk nem kerülnek bele. Az eredeti fájl a kijelölt uploads mappában megmarad.

A bemutatott minta más intézmény órarendje; annak személyneveit nem töltöttük be Bánki-adatként. A csomag saját, egyértelműen DEMO jelzésű órarendeket tartalmaz.

## Feltöltés az adminban

1. Nyisd meg a rejtett admincímet; válaszd az **Órarendek feltöltése → Órarend feltöltése** menüpontot.
2. Válassz osztályt. A tanév az osztály adatához tartozik. Hiányzó osztályt előbb az Osztályok menüben vegyél fel.
3. Adj verziónevet, például „Őszi órarend – november 30-tól”, és érvényességi kezdődátumot.
4. Töltsd fel az eredeti képet/PDF-et. Képnél 20 MB / 60 megapixel, PDF-nél 50 MB / 400 oldal a felső korlát.
5. A kereshető adatokhoz tölts fel aSc XML-t vagy a megadott mintát követő CSV-t. Ez opcionális: kép önmagában is közzétehető, ilyenkor még nincs tantárgy/tanár szerinti keresés vagy óraszám.
6. Jelöld a **Közzétett** mezőt, majd ments. Nézd meg a honlapon a képet és a kereshető sorokat, ellenőrizd, hogy ugyanaz a kiadás került-e mindkét fájlba.

Új kiadáshoz új feltöltést készíts. Az előző változat megmarad. Osztályonként a legújabb, már érvényes és közzétett kiadás jelenik meg, azonos dátumnál az utoljára létrehozott. Jövőbeli vagy piszkozat kiadás és nem közzétett osztály órarendje nem nyilvános. Korábbi, még közzétett kiadás közvetlen letöltési címe továbbra is él; visszavonáshoz vedd ki a Közzétett jelölőt.

Meglévő kiadás szerkesztésekor csak egy új adatfájl megadása cseréli le a kereshető sorokat. A hibás import nem írja felül a korábbi kiadást. A forrás XML/CSV megmarad, csak jogosult admin töltheti le; a más osztályokat is tartalmazó XML nem nyilvános.

## aSc XML – egyszeri előkészítés

Az aSc hivatalos leírása szerint az export menüje: **File → Export → aSc Timetables 2012 XML**. A menüpont neve verziótól és nyelvtől függhet. Az iskola teljes exportja is használható; feltöltésenként csak a kiválasztott osztály órái kerülnek a keresőbe.

Ha a honlapon „DEMO 9.A”, az XML-ben „9.A” a név, az **Osztály neve az aSc XML-ben** mezőbe írd: `9.A`. Az egyezés a név vagy rövid név alapján történik, nem az exportonként változó belső azonosítókra támaszkodik.

Támogatott adatstruktúra:

| Adat | XML-tábla / mezők |
|---|---|
| Osztály, tantárgy, tanár, terem | `classes`, `subjects`, `teachers`, `classrooms`: `id`, `name` (vagy rövid név) |
| Csoportok | `groups`: `id`, `name`, `classid` |
| Csengetés | `periods`: `period`, `starttime`, `endtime` |
| Tanóra | `lessons`: `id`, `classids`, `subjectid`, `teacherids`, `groupids`, `classroomids`, `periodspercard` |
| Beosztás | `cards`: `lessonid`, `days` (ötnapos 0/1 maszk) vagy `day` (1–5), `period`, opcionális `durationperiods`, `weeks` |

Az egyes hivatkozások egyes számú `classid`, `teacherid` stb. alakja is használható. Közvetlenül a `card` elembe írt adatok is feldolgozhatók. A dupla óra a hossz alapján egy bejegyzés, két tanóra; párhuzamos csoportok külön sorok. Heti ciklusnál `1` = minden hét, `10` = A hét, `01` = B hét. A napok hétfőtől péntekig támogatottak. Több féléves beosztást külön félévenként, külön kiadásként exportálj.

A `assets/orarend-minta.xml` saját tesztminta a támogatott struktúrára, nem az iskola szoftveréből kapott export. A kép nem tartalmazza az XML-struktúrát: **az iskola tényleges XML-exportjával a kompatibilitás még ellenőrzendő**. Eltérő mezőknél az import hibát jelez; nem találgat adatokat. Ha hiányoznak a csengetési idők, az aSc exportbeállítását kell kiegészíteni, vagy a CSV-mintát használni.

Hivatalos források:
- [aSc: XML export](https://help.edupage.org/?lang_id=1&p=u1/u3/u64/t699)
- [aSc: XML adatstruktúra és dokumentáció](https://help.edupage.org/?lang_id=1&p=u1/u3/u64/t690)

## CSV vagy kézi rögzítés

A CSV-minta az adminfeltöltőből letölthető, és az `assets/orarend-minta.csv` fájlban is benne van. UTF-8 kódolás, pontosvessző az elválasztó, első sor a fejléc:

```text
nap;ora;hossz;kezdes;vege;tantargy;tanar;terem;csoport;hetek
```

- `nap`: hétfő = 1, péntek = 5.
- `ora`: kezdő óra sorszáma, 0–20.
- `hossz`: egymást követő tanórák száma, dupla óránál 2.
- `kezdes`, `vege`: például `07:40`, `08:25`.
- Üres csoport = egész osztály. Minden csoport külön sor; két párhuzamos csoport óraszáma egyezhet.
- Több tanár pontosvesszős felsorolása idézőjelek közé kerül a CSV-ben, például `"Minta Anna; Minta Béla"`.
- A `hetek` mező a fenti 0/1 ciklusjelölés.

A **Kereshető tanórák** menüben a sorok kézzel is felvehetők és szerkeszthetők. Nincs automatikus OCR: a kép rövidítéseiből és osztott celláiból nem készít ellenőrizetlen statisztikát. A kép és az adatsorok tartalmi egyezését a feltöltő ellenőrzi.

## Keresés, kimutatás

A nyilvános Órarendek oldalon osztály, nap, tantárgy, tanár, terem és csoport alapján szűrhetők az adatok. A szűrés a szöveges sorokat érinti; az eredeti kép teljes marad.

Az admin **Órarendkereső és statisztikák** oldalán tanév/osztály/ciklushete szerint lehet keresni, az eredményt CSV-be menteni. Az alapnézet a legújabb közzétett tanév, azon belül minden osztály aktuális kiadása. A letöltés minden találatot tartalmaz; a képernyőn legfeljebb 300 sor jelenik meg.

A „csoporttanóra” minden csoport óráját számolja. Két párhuzamos csoport dupla órája 4 csoporttanóra, de 2 foglalt osztály–óra hely. Közös tanításnál minden felsorolt tanár megkapja az óraszámot. Összevont osztályoknál az osztályonként feltöltött kiadások külön számítanak: a tanári összesítés nem teljes intézményi terhelés-/bérszámfejtési kimutatás. A régi kézi `Lesson` rekordok és az adatfájl nélküli képek nem szerepelnek a statisztikában.

## Jogosultságok és mentés

Az órarendkezelő szerkesztőnek a `Timetable` és `TimetableEntry` modellek megfelelő megtekintési/hozzáadási/módosítási/törlési jogai kellenek. Új importhoz tanóra-hozzáadás, meglévő sorok cseréjéhez törlési jog is szükséges. Az eredeti XML adminletöltéséhez órarend-megtekintési jog kell. Minden mentés CSRF-védett és műveletnaplóba kerül.

A meglévő mentőparancs az adatbázissal együtt a feltöltött eredeti fájlokat és XML/CSV adatfájlokat is menti. A `start-demo` külön `data-demo` mappájának mentésekor ezt az adatkönyvtárat add meg a `DATA_DIR` környezeti változóval.
