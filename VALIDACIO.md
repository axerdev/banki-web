# Átadási ellenőrzés

Ellenőrzés dátuma: 2026. november 4.

## Sikeres ellenőrzések

- **35 automatizált teszt**, Python 3.12.14 és a mellékelt, rögzített függőségek mellett.
- Minden nyilvános főoldal és adatbázisos tartalomoldal renderelése; piszkozatok és jövőre időzített hírek elrejtése.
- Hírkeresés, kategória- és évszűrés, tanárkeresés, dokumentumletöltés és PDF-olvasó hozzáférési szabályai.
- Kötelező TOTP-belépés, OTP-visszajátszás tiltása, hiányzó CSRF-token elutasítása, öt hibás jelszó utáni zárolás.
- Jogosultságok: a tartalomszerkesztő nem érheti el a felhasználók kezelését.
- Mind a nyolc tartalomtípus adminűrlapjának renderelése; valódi admin POST-kérésben több kép feltöltése, WebP-re alakítása és cikkmentés.
- HTML-tisztítás a mentésnél és szerkesztőben; hamis kép, SVG, túl nagy kép és hibás PDF-fejléc elutasítása.
- TOTP-regisztráció és eszközcsere; megbízható proxy IP-címének kezelése.
- JSON / WordPress XML import, dátummegőrzés, duplikációkihagyás, próbaüzem és tranzakciós visszagörgetés.
- Ismételten futtatható demóadat-feltöltés: a már szerkesztett főcím megmarad.
- **25 nyilvános demóoldal bejárása**, hibás belső oldallink nélkül.
- `manage.py check`: nincs figyelmeztetés vagy hiba.
- `makemigrations --check --dry-run`: nincs hiányzó migráció.
- `collectstatic`: sikeres statikusfájl- és tömörített verzió-előkészítés.
- A két JavaScript-fájl szintaktikai ellenőrzése sikeres.

## Vizuális ellenőrzés

A főoldal asztali böngészőben megnyílt; a tipográfia, fő grafika, navigáció és kezdő elrendezés szemrevételezése megtörtént. Az első ellenőrzésen talált hiányzó nyílgrafikákat és színes emoji-csillagot saját SVG-ikonok váltották fel; az épületgrafika egyik kitöltését is javítottuk.

A további böngészős megnyitást a környezet URL-hozzáférési szabálya elutasította. Emiatt a javítás utáni teljes vizuális kör, a mobilnézet, a JavaScriptes szövegszerkesztő és képnagyító interaktív próbája, valamint a böngésző saját PDF-megjelenítése **még nem tekinthető vizuálisan végigellenőrzöttnek**. Ezekhez a README zsűribemutatási menete használható. Az érintett szerveroldali oldalak, űrlapok és mentések automatizált tesztje sikeres.

## Éles környezetben ellenőrizendő

Docker nem volt elérhető az átadási környezetben, ezért a mellékelt Compose/Caddy összeállítás éles indítása, a DNS, a tanúsítványkiadás és a szerveres helyreállítás nem történt meg. A forrás Linuxos Python-környezetben működött; a telepítési fájlok kiinduló konfigurációk.

Éles Django-beállítással a telepítési ellenőrzés két, dokumentált figyelmeztetést ad: HSTS `includeSubDomains` és preload nincs engedélyezve. A saját hoszt HTTPS/HSTS-védelme aktív; az összes iskolai aldomain ismerete nélkül nem terjesztettük ki ezt rájuk.

A jogi szövegek, iskolai adatok, képzések, tanárnevek, dátumok, fotók és könyvek véglegesítésre várnak. A régi blog tényleges importálása a forrásexport hiányában még nem történt meg. A projekt nem kapott külső biztonsági auditot vagy terheléses vizsgálatot.
