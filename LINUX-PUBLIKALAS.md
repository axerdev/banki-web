# Publikálás Linux-szerveren

Új, erre a honlapra szánt Ubuntu/Debian szerverhez, sudo jogosultsággal. Ha más szolgáltatás is működik rajta, az üzemeltető illessze be a beállításokat; meglévő webszerver-konfigurációt ne írjatok felül.

**Django + SQLite** tárolja a tartalmat. **Waitress** futtatja az alkalmazást, **systemd** indítja újra, **Caddy** kezeli a nyilvános HTTPS-kapcsolatot. Windowsos fejlesztéshez ugyanez a Python-kód használható.

## 1. Domain és projekt

Legyen a szerver IP-címére mutató domain/aldomain. DNS: A rekord a nyilvános IPv4-címre; AAAA csak működő IPv6 mellett. Nyitott 80/TCP és 443/TCP szükséges. A 8000-es port csak helyben hallgat, azt nem kell az internetnek megnyitni. A leírás közvetlen Caddy-kapcsolatra készült, további CDN/proxy nélkül.

SFTP-vel másold a ZIP-et a szerverre, majd a saját felhasználód mappájában:

```bash
sudo apt update
sudo apt install python3 python3-venv unzip
unzip Banki-Donat-Weboldal.zip
sudo useradd --system --user-group --home-dir /srv/banki-web --shell /usr/sbin/nologin banki
sudo mkdir -p /srv/banki-web
sudo cp -a banki-web/. /srv/banki-web/
sudo chown -R banki:banki /srv/banki-web
cd /srv/banki-web
sudo -u banki python3 -m venv .venv
sudo -u banki .venv/bin/python -m pip install -r requirements.lock.txt
```

Már létező `banki` felhasználót nem kell újra létrehozni. Python 3.12 vagy újabb ajánlott. Éles szerverre ne másolj DEMO-adatbázist.

## 2. Titkos beállítás és tartalom

```bash
sudo python3 scripts/configure_production.py
sudo chown root:banki /etc/banki-web.env
sudo chmod 640 /etc/banki-web.env
sudo -u banki .venv/bin/python scripts/production.py migrate
sudo -u banki .venv/bin/python scripts/production.py seed_content
sudo -u banki .venv/bin/python scripts/production.py createsuperuser
sudo -u banki .venv/bin/python scripts/production.py collectstatic --noinput
sudo -u banki .venv/bin/python scripts/production.py check --deploy
```

A konfiguráló a valódi domaint kéri, erős véletlen kulcsot és egyedi adminútvonalat készít. A kiírt admincímet őrizd meg. Meglévő konfigurációt nem ír felül. A saját adminfiókhoz erős jelszót válassz; a gyenge jelszó figyelmeztetését ne ugord át.

A `production.py` az `/etc/banki-web.env` fájlt használja, `DEBUG=0` mellett. A HSTS aldomain/preload figyelmeztetés szándékos lehet: ezek nincsenek bekapcsolva, hogy a többi aldomain működését ne változtassuk meg. Más figyelmeztetést vizsgáljatok meg.

## 3. Folyamatos működés

```bash
sudo cp deploy/banki-web.service /etc/systemd/system/banki-web.service
sudo chown -R root:root /srv/banki-web
sudo chown -R banki:banki /srv/banki-web/data
sudo chmod -R u+rwX,go-rwx /srv/banki-web/data
sudo systemctl daemon-reload
sudo systemctl enable --now banki-web
sudo systemctl status banki-web --no-pager
```

Az állapot legyen **active (running)**. A szolgáltatás a `data/` mappát írhatja, a forráskódot nem. Hibanapló:

```bash
sudo journalctl -u banki-web -n 80 --no-pager
```

## 4. Caddy és automatikus HTTPS

Új szerveren a [hivatalos Caddy-telepítés](https://caddyserver.com/docs/install#debian-ubuntu-raspbian):

```bash
sudo apt install debian-keyring debian-archive-keyring apt-transport-https curl gnupg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo chmod o+r /usr/share/keyrings/caddy-stable-archive-keyring.gpg /etc/apt/sources.list.d/caddy-stable.list
sudo apt update
sudo apt install caddy
sudo cp /srv/banki-web/deploy/Caddyfile /etc/caddy/Caddyfile
sudo nano /etc/caddy/Caddyfile
```

Az `iskola.example.hu` helyére írd a saját domaint. Nano: Ctrl+O, Enter, Ctrl+X.

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
sudo systemctl status caddy --no-pager
```

A Caddy tanúsítványt kér, HTTPS-re irányít és megújítja a tanúsítványt. [Feltételek és működés](https://caddyserver.com/docs/automatic-https). A domain és a nyitott portok legyenek rendben. Nginxet/Apache-ot ne indíts ugyanarra a portra.

Ha helyi tűzfalat használtok, a 80/443 portot engedni kell. Új tűzfal bekapcsolása előtt a saját SSH-port is legyen engedélyezett. A szolgáltatói tűzfal beállítása külön lépés.

## 5. Átadás előtti ellenőrzés

- HTTPS-en működjön a főoldal, a képek és a PDF-lapozó.
- Az egyedi admincímen lehessen belépni; kijelentkezve ne lehessen tartalmat módosítani.
- Piszkozat és annak nem publikált képe privát ablakban ne legyen elérhető.
- `/uploads/`, `/data/school.sqlite3`, `/config/settings.py`, `/.env` ne adjon fájlt vagy könyvtárlistát.
- A tanév, képzések, tanári névsor és jogi tájékoztatók legyenek jóváhagyottak.
- Újraindítás után is induljon a szolgáltatás.

A csomag nem állította át az iskola domainjét és nem lett külső szerverre telepítve. A Caddy/systemd beállítás végső próbáját a tényleges szerveren kell elvégezni.

## 6. Mentés

Az összehangolt adatbázis- és fájlmentés idejére rövid leállás szükséges:

```bash
sudo systemctl stop banki-web
sudo /srv/banki-web/.venv/bin/python /srv/banki-web/scripts/production.py backup_school --output /var/backups/banki-web
sudo systemctl start banki-web
```

Hibás mentés után is indítsd vissza az alkalmazást. Ellenőrizd a kiírt ZIP-et, és másold másik gépre is. A mentés az adatbázist és feltöltéseket tartalmazza. Külön őrizd a kód adott verzióját, az `/etc/banki-web.env`, `/etc/caddy/Caddyfile` és systemd fájlokat. A mentés és a titkos beállítás nem kerülhet nyilvános Gitbe.

Visszaállítás: leállítás, a jelenlegi állapot mentése, a kiválasztott mentés kibontása **külön mappába**. Ellenőrzés után a `school.sqlite3` és `uploads/` kerüljön a projekt `data/` mappájába. A megfelelő v2-kódverziót használd, állítsd vissza a `banki:banki` tulajdonost, majd indíts. Előbb külön tesztpéldányon próbáljátok ki. Az `image-cache/` és `pdf-cache/` újragenerálható.

## 7. Frissítés

Minden változás előbb saját gépen tesztelendő. Mentés és szolgáltatásleállítás után másold be az új forrásfájlokat. A `data/`, `.venv/` és titkos konfiguráció ne legyen felülírva.

```bash
cd /srv/banki-web
sudo .venv/bin/python -m pip install -r requirements.lock.txt
sudo -u banki .venv/bin/python scripts/production.py migrate
sudo .venv/bin/python scripts/production.py collectstatic --noinput
sudo -u banki .venv/bin/python scripts/production.py check --deploy
sudo systemctl restart banki-web
```

Az üzemeltető tartsa naprakészen a rendszert és függőségeket, figyelje a tárhelyet és naplókat, és rendszeresen próbálja ki a mentés visszaállítását. A forráskód és az adatbázis-migrációk együtt alkotnak egy verziót.
