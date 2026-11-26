# TÉR — iskolai weboldal alap

Többoldalas, magyar nyelvű, saját Linux-szerveren futtatható Django-projekt. A **Tér Gimnázium kitalált név**, az összes kezdőtartalom cserélhető. A grafikai irány: sötétkék, visszafogott sárga, törtfehér; erős tipográfia, szerkesztett rácsok, plakátszerű részletek. A csomag a teljes, módosítható forrást tartalmazza.

## 1. Gyors indítás a saját gépeden

Python 3.12 vagy 3.13 szükséges. A parancsokat a kicsomagolt `iskola-web` könyvtárban futtasd.

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/configure.py --dev
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

**Windows PowerShell:**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/configure.py --dev
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Nyisd meg: **http://127.0.0.1:8000/**. A `runserver` helyi fejlesztésre való. A konfiguráló egyszer hoz létre véletlen titkos kulcsot és admincímet; meglévő `.env` fájlt nem ír felül.

### Adminfiók és kétlépcsős belépés

Egy másik terminálban, az aktivált virtuális környezetben:

```bash
python manage.py createsuperuser
python manage.py enroll_totp SAJAT_FELHASZNALONEV
```

Windows alatt minden `python` helyett használható `.\.venv\Scripts\python.exe`.

1. Adj meg saját, egyedi, legalább 12 karakteres jelszót. Nincs előre beállított admin vagy jelszó.
2. Az `enroll_totp` által mutatott kulccsal vegyél fel időalapú, 6 jegyű / 30 másodperces TOTP-fiókot egy hitelesítő alkalmazásba.
3. A terminálban írd be a telefonon látható kódot. A rendszer csak helyes kód után menti az eszközt.
4. Várd meg a következő kódot, majd nyisd meg a `.env` fájl `ADMIN_PATH` értékének megfelelő címet: `http://127.0.0.1:8000/<ADMIN_PATH>`.
5. Az első belépési lépés azonosítja a fiókot. Ezután válaszd ki a **Hitelesítő alkalmazás** eszközt, és add meg ismét a jelszót és az aktuális kódot. A jelszót nem írjuk vissza a HTML-be.

Az adminlink nem szerepel a menüben, a láblécben, az oldaltérképben vagy a robots.txt-ben. A biztonságot a jelszó, kötelező TOTP, jogosultságok és támadáskorlátozás adja; a cím elrejtése csak kiegészítés.

## 2. Mit kapsz?

| Terület | Kész funkció |
| --- | --- |
| Főoldal | Bemutatkozás, történet, épület, kiemelt és friss hírek, célcsoportos gyorslinkek, események |
| Hírek | Keresés, kategóriák, lapozás, külön cikkoldal, képgaléria, piszkozat és időzítés |
| Iskolai élet | Diákoknak/szülőknek/tanároknak közös oldal, PDF-órarendek, kereshető tanártáblázat, osztályalbumok |
| Öregdiákok | Év szerinti tablószűrés, nagyítható képek, jubileumi PDF-könyvek böngészős olvasása és letöltése |
| Felvételi | Képzési lista és részletes képzési oldalak, épület- és teremalbumok, dátumok, letölthető tájékoztatók |
| Tájékoztatók | Adminból szerkeszthető külön oldalak, kapcsolható lábléclinkek |
| Admin | Formázott szövegszerkesztő, több kép feltöltése, galériák, táblázatból szerkeszthető tanáradatok |
| Üzemeltetés | Docker Compose, Gunicorn, Caddy HTTPS, SQLite-mentés, tesztek, blogimport |

A PDF-könyvek **beágyazott böngészős olvasóban megjeleníthetők és letölthetők**. PDF-nézetet nem támogató mobilböngészőn a letöltési link használható. Ez a verzió nem tartalmaz animált lapozókönyvet. Az órarend feltöltött PDF, nem automatikus órarendgenerátor. A keresés az SQLite beépített keresési képességeit használja; összetett kereséshez később külön kereső vagy PostgreSQL adható.

## 3. Hol mit szerkessz?

| Tartalom | Admin menüpont |
| --- | --- |
| Iskolanév, logófelirat, bemutatkozás, fő kép, történet, cím és e-mail | **Arculat és alapszövegek** |
| Főoldali információs sáv, aloldalak bevezetői | **Arculat és alapszövegek** |
| Blogbejegyzések, borító, galéria | **Hírek / blogbejegyzések** |
| Tabló, osztálykép, épület- vagy teremképek | **Képalbumok** — a megfelelő típussal |
| Név, tantárgy, szerepkör, nyilvános iskolai e-mail | **Tanárok** — a lista legtöbb oszlopa közvetlenül szerkeszthető |
| Képzéskód, képzési hossz, ismertető | **Képzések** |
| Órarend, jubileumi könyv, iskolai vagy felvételi PDF | **Dokumentumok / órarendek** |
| Nyílt nap, határidő, egyéb esemény | **Fontos dátumok** |
| Adatvédelem, impresszum, egyéb szöveges oldal | **Tájékoztató oldalak** |

### Hír készítése

Adj címet, URL-nevet, rövid bevezetőt, majd írd meg a szöveget. A szerkesztő félkövér és dőlt szöveget, címsorokat, listákat, idézetet és hivatkozást támogat. A **HTML** gomb forrásmódra vált; módosítás után ments, így a szerver biztonságosan tisztítja a HTML-t, és újranyitáskor formázva látod.

A galériaképeket egyszerre is kijelölheted. Mentés után a képaláírásokat pontosítsd, az inline sorokban állítsd be a sorrendet. Piszkozat nem látszik a látogatóknak. **Közzétett** állapot és jövőbeli dátum esetén a hír az adott időponttól jelenik meg — ehhez nem kell háttérfeladat.

A formázott szövegbe másolt külső képek és beágyazások nem maradnak meg: a képekhez használd a borító vagy galéria feltöltést. A szerkesztő függőségmentes, alap formázásra készült; táblázatos dokumentumszerkesztőre bővítéskor érdemes dedikált editort választani. JavaScript nélkül HTML-textarea marad elérhető.

### Album és dokumentum

Új albumnál válassz típust, évszámot és címet, tölts fel képeket, majd jelöld **Nyilvános** állapotúnak. Egyszerre maximum 15 kép, összesen 35 MB; képenként maximum 12 MB / 24 megapixel. JPG, PNG és WebP fogadható el; a rendszer legfeljebb 2600 px méretű WebP-re alakítja, eltávolítva a képi metaadatokat. Nagy, apró betűs tablónál ez a méret korlát lehet: a `school/security.py` képméret-határai módosíthatók.

A dokumentumok maximum 25 MB-os PDF-ek. A fájlkiterjesztés és PDF-fejléc ellenőrzött, de ez **nem vírusvizsgálat vagy teljes PDF-tartalomelemzés**. Dokumentumot csak megbízható szerkesztő töltsön fel. A nyilvános végpont alapból letöltésként szolgálja ki őket; az olvasónézet ugyanazon eredetű keretbe ágyazható PDF-választ kér.

**Minden feltöltött kép nyilvános médiának számít**, és a közvetlen cím birtokában megnyitható akkor is, ha az album/cikk piszkozat. Bizalmas, belső használatra szánt fájlokhoz később jogosultságot ellenőrző médiakiszolgálás szükséges. A PDF-ek közvetlen `/media/` elérését az éles Caddy tiltja; a publikálási állapotot a Django letöltési végpont ellenőrzi.

## 4. Meglévő blog áthozása

A forrásblog címe vagy exportja nem állt rendelkezésre, ezért a csomag **nem tartalmaz átmásolt eredeti bejegyzéseket**. Két importút kész:

```bash
# Ellenőrzés adatbázis-módosítás nélkül
python manage.py import_posts examples/posts.json --dry-run

# JSON import alapból piszkozatként
python manage.py import_posts sajat-bejegyzesek.json

# WordPress: Eszközök → Exportálás → Bejegyzések → WXR 1.2 XML
python manage.py import_posts wordpress-export.xml

# Csak átnézett anyagnál: azonnali közzététel
python manage.py import_posts sajat-bejegyzesek.json --publish
```

A `examples/posts.json` mutatja a mezőket. Átkerül a cím, URL-név, szöveg, bevezető, dátum, támogatott kategória és forráslink. Azonos URL-név esetén a meglévő hír kimarad: nincs véletlen felülírás. Hibás rekordnál a teljes import visszagörgetődik. WordPressnél a nem publikált és jelszóval védett cikkek kimaradnak; az egyedi WP-kategóriákat utólag kell besorolni.

Képek, csatolmányok, összetett WordPress-blokkok, hozzászólások és külső beágyazások nem migrálódnak automatikusan. A galériákat helyi, ellenőrzött fájlokból töltsd fel. A régi URL-ek átirányítását a tényleges forrás ismeretében kell megadni a Caddyben vagy külön Django-útvonalakkal.

## 5. Telepítés saját Linux-szerverre

Ez a csomag nincs éles szerverre telepítve. A szerverhez Docker Engine és Docker Compose v2 szükséges. A hivatalos telepítési leírás: https://docs.docker.com/engine/install/

1. A domain A/AAAA rekordja mutasson a szerverre. Csak működő IPv6 esetén hagyj meg AAAA rekordot.
2. A külső tűzfalon a 80/TCP és 443/TCP legyen elérhető; a 443/UDP opcionális HTTP/3-hoz. A 8000-es portot nem tesszük ki a hosztra.
3. Másold ki a forrást például `/opt/iskola-web` alá. Az éles konfiguráció új, saját `.env` legyen; ne tölts fel fejlesztői adatbázist vagy tesztfiókot.
4. A projektkönyvtárban:

```bash
python3 scripts/configure.py --domain iskola.sajatdomain.hu
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py enroll_totp SAJAT_FELHASZNALONEV
docker compose exec web python manage.py check --deploy
```

A Caddy a beállított domainhez intézi a HTTPS-t. A Django Gunicorn mögött fut; a statikus fájlokat WhiteNoise, a nyilvános képeket Caddy szolgálja ki. Az adatbázis és a képek a `school_data` köteten, a tanúsítványok külön köteten maradnak meg.

Ha a szerveren még nincs tartalom, az adminból feltölthető az egész oldal. **Külön bemutatótelepítésen** az alábbi paranccsal töltheted be a mintákat:

```bash
docker compose exec web python manage.py seed_demo
```

A `seed_demo` meglévő szöveget nem ír felül. Éles oldalon csak a végleges intézményi tartalom maradjon. A demókapcsoló kikapcsolása önmagában nem cseréli ki a mintaszövegeket!

### Proxy és HTTPS

A mellékelt Compose pontosan egy megbízható proxyt feltételez. A `TRUST_PROXY=1` csak így használható: a Gunicorn nem érhető el közvetlenül az internetről, és a Caddy a továbbított fejléceket kezeli. Új proxy/CDN vagy közvetlen Gunicorn-port bevezetésekor újra kell tervezni az IP- és HTTPS-fejlécek megbízhatóságát.

HSTS élesben egy évre aktív a saját hoszton. Az `includeSubDomains` és a preload szándékosan nincs bekapcsolva, mert az iskola más aldomainjeit nem ismerjük. A `check --deploy` ezekre két figyelmeztetést jelezhet (`security.W005`, `security.W021`); ezeket csak a teljes domain HTTPS-helyzetének ismeretében kapcsold be. Más figyelmeztetést külön vizsgálj meg.

### Jogosultságok, helyreállítás, naplózás

- A napi szerkesztőkhöz külön **staff** felhasználót és szűk jogosultságú csoportokat készíts. A szuperfelhasználó üzemeltetői fiók legyen. Minden staff felhasználóhoz külön `enroll_totp` szükséges.
- Öt sikertelen belépés után a felhasználónév vagy IP 15 percre zárolódik; közös iskolai IP esetén ez más szerkesztőre is hatással lehet. Az OTP-készülék ezen felül exponenciálisan lassítja a hibás kódpróbákat.
- A szerver órája legyen pontos. Egy sikeresen használt OTP-kód nem használható újra.
- Elveszett telefon: biztonságos szerverkonzolon `python manage.py enroll_totp NEV --reset`. Sikeres új kód után lecseréli a régi eszközt. A korábbi eszközhöz kötött munkamenet többé nem ad adminhozzáférést.
- Elfelejtett jelszó: `python manage.py changepassword NEV`. Nincs nyilvános regisztráció és nincs e-mailes jelszó-visszaállító.
- A beépített Django admin változásnaplója rögzíti az adminból végzett módosításokat; az Axes a belépési próbákat tárolja, beleértve a felhasználónevet és IP-címet. A megőrzés és takarítás rendjét állítsd be az intézményi szabályok szerint. Üzemeltetési napló ne legyen nyilvános.
- TLS, HttpOnly/SameSite munkamenet, CSRF, HTML-szűrés, Content Security Policy, védett jelszóhashelés és kötelező 2FA szerepel a kezdőprojektben. Ezek nem helyettesítik a frissítést, mentést és az éles környezet felülvizsgálatát.

### Mentés és frissítés

A mentés alatt ne tölts fel vagy cserélj médiát; így a fájlok és az adatbázis együtt konzisztens állapotot adnak.

```bash
docker compose exec web python manage.py backup_site /data/mentes-2026-11-04.tar.gz
docker compose cp web:/data/mentes-2026-11-04.tar.gz ./mentes-2026-11-04.tar.gz
```

A dátumot cseréld az aktuálisra. A mentést másold külön, hozzáféréssel védett tárolóra. Az archívum felhasználói jelszóhasheket és TOTP-titkokat is tartalmaz. A `.env` külön, biztonságosan mentendő. A saját forrást Gitben verziózd; `.env`, `data/`, mentések és virtuális környezet ne kerüljön Gitbe.

Visszaállításkor állítsd le a webalkalmazást, csomagold ki a mentést a `school_data` kötetre (`db.sqlite3` és `media/`), állítsd vissza a 10001-es UID tulajdonjogát, majd indítsd újra. Egy külön tesztkörnyezeten rendszeresen próbáld ki a visszaállítást. Ne használd a `docker compose down -v` parancsot, ha meg akarod tartani az adatokat.

A feltöltött, már nem hivatkozott képeket a rendszer szándékosan nem törli automatikusan; időnként ellenőrzött médiatakarítás kellhet. Az egyszerű SQLite jó indulás egy kis szerkesztőséghez. Több párhuzamos szerkesztő, magas írásterhelés vagy több alkalmazáspéldány esetén térj át PostgreSQL-re és közös médiatárolóra.

Függőségfrissítés: az engedett tartományokat a `requirements.in`, a tesztelt pontos verziókat a `requirements.txt` tartalmazza. Külön tesztkörnyezetben frissíts, futtasd a teszteket, és csak a sikeresen ellenőrzött csomagot telepítsd. Egy későbbi Django-frissítés új adatbázis-migrációkat is hozhat.

## 6. Fejlesztői térkép

| Fájl / mappa | Felelősség |
| --- | --- |
| `school/models.py` | Tartalomtípusok és mezők |
| `school/admin.py`, `school/forms.py` | Adminfelület, táblázatok, többszörös képfeltöltés |
| `school/views.py`, `config/urls.py` | Oldalak, keresés, publikálási szabályok |
| `templates/base.html` | Fejléc, menü, lábléc |
| `templates/school/` | Külön oldalankénti sablonok |
| `school/templates/widgets/` | Az admin szövegszerkesztő sablonja |
| `static/css/site.css` | Teljes arculat; a `:root` blokkban színek és fő méretek |
| `static/js/site.js` | Mobilmenü, képnagyítás |
| `static/js/editor.js` | Admin szövegformázó |
| `static/img/`, `static/demo/` | Saját SVG illusztrációk és ezek WebP-mintái |
| `school/security.py` | HTML-tisztítás, képújrakódolás, feltöltési határok |
| `school/management/commands/` | Demó, import, 2FA-beállítás, mentés |
| `school/tests.py` | Integrációs, hozzáférési és validációs tesztek |
| `deploy/`, `compose.yaml` | Linux telepítés |

Nem kell Node.js vagy frontend build. A központi színek: `--navy: #172b43`, `--yellow: #f0cf4d`, `--paper: #faf9f5`. Az általános menüfeliratok és rövid felületi szövegek a sablonokban, az intézményspecifikus tartalmak az adminban találhatók. Új modellmezőnél futtasd: `python manage.py makemigrations`, majd `python manage.py migrate`.

## 7. Bemutatás a zsűrinek

1. Főoldal: arculat, célcsoportok, történet, friss hírek.
2. Hírek: keresés, kategóriaszűrés, cikk és nagyítható galéria.
3. Öregdiákok: év szerinti szűrés, tablók, jubileumi könyv helye.
4. Iskolai élet: tantárgy szerinti tanárkeresés, órarend és osztályalbum.
5. Felvételi: képzések önálló oldalakkal, épületgaléria.
6. Admin: saját 2FA-belépés, új piszkozat, kép feltöltése, publikálás. Ezután mutasd meg a nyilvános oldalon a változást.
7. Mobil nézet: menü, egymás alá rendeződő blokkok, görgethető tanártáblázat, billentyűzetes fókusz.

Élesítés előtt a valódi iskolanév, kontaktadatok, képzési kódok, dátumok, fotók, PDF-ek és intézményi tájékoztatók szükségesek. A jogi oldalak **kitöltendő vázlatok**, nem kész megfelelőségi nyilatkozatok; a végleges szöveget az intézmény felelősével ellenőriztessétek. A példák tanárnevei és eseményei kitaláltak.

## 8. Ellenőrzés és korlátok

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py collectstatic --noinput
```

Az elkészítéskor az alkalmazásszintű tesztek, statikusfájl-előkészítés és böngészős ellenőrzés történtek meg. Az átadáskori részletes eredményt a `VALIDACIO.md` tartalmazza. Külső Linux-szerveren a Docker/HTTPS telepítést és a valódi tanúsítvány kiadását az adott infrastruktúrán kell ellenőrizni.

Hivatalos műszaki háttér:

- Django deployment checklist: https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
- Django OTP admin: https://django-otp-official.readthedocs.io/en/stable/auth.html
- Django Axes: https://django-axes.readthedocs.io/en/stable/
- Caddy reverse proxy: https://caddyserver.com/docs/caddyfile/directives/reverse_proxy

Az egyedi projektkód és az SVG-illusztrációk szabadon módosíthatók a feladathoz. A külső könyvtárakra saját licenceik vonatkoznak.
