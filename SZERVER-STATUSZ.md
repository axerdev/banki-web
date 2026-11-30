# Szerver státusz és vezérlés

A rendszergazda (`is_active`, `is_staff`, `is_superuser`) a vezérlőpult **Szerver státusz** kártyájáról vagy az oldalsó menüből nyitja meg a `/<ADMIN_PATH>/status/` oldalt. Látható az adatbázis elérhetősége, operációs rendszer, Python, webfolyamat-azonosító, a státuszmodul folyamaton belüli futásideje, szabad lemezterület, helyi Git-ág/commit, a vezérlő elérhetősége és az utolsó művelet. Az oldal kézzel frissíthető. Ez nem külső rendelkezésreállás-monitor: leállt webalkalmazásból nem érhető el.

Az újraindítás a **webalkalmazást** érinti, nem az operációs rendszert. A frissítés az `origin` konfigurált ágának legutolsó commitját telepíti (nem a legújabb GitHub Release-t). A `git fetch` + ellenőrzött `git merge --ff-only` a pull két lépésre bontott megfelelője; eltérő előzmény vagy helyi módosítás esetén megáll, nem dob el munkát. GitHub-token nem kerül a böngészőbe.

## Közös beállítás

1. Telepítsd a változtatásokat, majd a projekt virtuális környezetében futtasd: `python manage.py migrate` és `python manage.py collectstatic --noinput`.
2. A webalkalmazás és a külön vezérlő ugyanazt a környezeti fájlt és SQLite-adatkönyvtárat használja. A `.env`-ben:

   ```dotenv
   SERVER_CONTROL_ENABLED=1
   SERVER_CONTROL_CONFIG=/etc/banki-control.json
   ```

   Windows alatt az utóbbi értéke `C:/ProgramData/Banki/control.json`.
   Alapértelmezésben a vezérlés tiltott; az állapotlap attól még használható.
3. A `deploy/control.*.example.json` megfelelő mintáját másold a fenti, repón kívüli helyre. Ellenőrizd a `branch` értékét (`git branch --show-current`), a programutakat és az `origin` címet (`git remote get-url origin`). A parancsok argumentumlisták, nem shell-szövegek.
4. A vezérlőhöz készíts **külön Python virtuális környezetet**, és abba is telepítsd a `requirements.lock.txt` függőségeit. Így Windows alatt a webalkalmazás csomagjait nem zárolja a futó vezérlő.
5. Egyetlen, folyamatosan futó vezérlőszolgáltatás indítsa a `python manage.py server_worker` parancsot. Ne a webszerver gyerekfolyamata legyen. Állítsd be az automatikus indulást és hibánál újraindítást.

A POST-műveleteket CSRF-védelem, szerveroldali jogosultságvizsgálat és megerősítő jelölőnégyzet védi. Egyidejűleg csak egy feladat állhat sorban vagy futhat. A vezérlő két másodpercenként ad életjelet, 30 másodperc után offline-nak látszik. A felület csak a két rögzített műveletet engedi, tetszőleges parancsot nem fogad.

## Ubuntu Server

Előfeltétel a meglévő `LINUX-PUBLIKALAS.md` szerinti Python, Git, Waitress, Caddy/HTTPS és `banki-web.service`. A következő példák `/srv/banki-web` telepítési könyvtárat használnak.

- A webszerver a meglévő `banki` felhasználóval fusson. A külön `banki-deploy` felhasználó legyen a `banki` csoport tagja; ez birtokolja és írhatja a repót, a webes `.venv`-et, a `staticfiles` és `backups` könyvtárat. A `banki` felhasználó a forráskódot és konfigurációt csak olvashassa, az adatkönyvtárat írhassa.
- Az adatkönyvtár és az SQLite-fájl közösen írható legyen a `banki` csoportnak. Használj csoportöröklést a könyvtárakon és `UMask=0007` értéket **mindkét** szolgáltatásnál, hogy az SQLite journal és az új médiafájlok is hozzáférhetők legyenek. A meglévő web service `NoNewPrivileges=true` beállítása maradhat.
- A `/etc/banki-web.env` és `/etc/banki-control.json` tulajdonosa root, csoportja banki, jogosultsága `0640` legyen. Csak a rendszergazda módosíthassa őket.
- Hozd létre az `/opt/banki-control-venv` környezetet, és telepítsd bele a projekt követelményeit. A Git/SSH hitelesítést a **banki-deploy** fiók alatt állítsd be, privát repóhoz csak olvasási jogú deploy kulccsal és ellenőrzött known_hosts bejegyzéssel. A Git ne kérjen interaktív jelszót. Kimenő GitHub/Python csomagtár elérés szükséges.

A `sudo visudo -f /etc/sudoers.d/banki-control` fájlba kizárólag a cél szolgáltatásra adj jogosultságot (ellenőrizd a `command -v systemctl` útját):

```sudoers
banki-deploy ALL=(root) NOPASSWD: /usr/bin/systemctl start banki-web.service, /usr/bin/systemctl stop banki-web.service, /usr/bin/systemctl restart banki-web.service
```

A worker service-ben ne legyen `NoNewPrivileges=true`, mert az megakadályozná a fenti szűkített sudo hívásokat. A worker nem rootként fut. A systemd unitokat csak root írhassa.

```sh
sudo install -m 0644 deploy/banki-control.service /etc/systemd/system/banki-control.service
sudo systemctl daemon-reload
sudo systemctl restart banki-web.service
sudo systemctl enable --now banki-control.service
sudo journalctl -u banki-control.service -n 100
```

A worker ne függjön a web service futásától: frissítéskor annak leállítása nem állíthatja le a workert.

## Windows

A projekt helye a mintában `D:\SULI\szunet-visszaszamlalo\banki-web`. Szükséges a Python, Git for Windows, a projekt `.venv` környezete, valamint a külön `C:\BankiControlVenv` worker-környezet:

```powershell
py -m venv C:\BankiControlVenv
C:\BankiControlVenv\Scripts\python.exe -m pip install -r requirements.lock.txt
```

Két külön Windows-szolgáltatás kell. Például a [WinSW](https://github.com/winsw/winsw) szolgáltatásburkolóval regisztrálhatók; a használt kiadáshoz tartozó telepítési útmutatót kövesd. A szolgáltatások pontos paraméterei:

| Beállítás | Webalkalmazás | Vezérlő |
|---|---|---|
| Szolgáltatásnév | `BankiWeb` | `BankiControl` |
| Program | `D:\SULI\szunet-visszaszamlalo\banki-web\.venv\Scripts\python.exe` | `C:\BankiControlVenv\Scripts\python.exe` |
| Argumentumok | `serve.py` | `manage.py server_worker` |
| Munkakönyvtár | a repó könyvtára | a repó könyvtára |
| Indítás | automatikus | automatikus |
| Hiba utáni helyreállítás | újraindítás | újraindítás |

Mindkettőnél `BANKI_ENV_FILE=C:/ProgramData/Banki/banki.env`, `PYTHONDONTWRITEBYTECODE=1` legyen. A `banki.env` tartalmazza a meglévő éles beállításokat is: `DEBUG=0`, `SECRET_KEY`, `ALLOWED_HOSTS`, `DATA_DIR`, HTTPS/proxy beállítások. A Git legyen elérhető a szolgáltatás fiókjának PATH-jában. A worker naplója védett helyre kerüljön és rotálódjon.

Másold a `deploy/service-control.ps1` fájlt a `C:\ProgramData\Banki\service-control.ps1` helyre, a Windows JSON mintát pedig `C:\ProgramData\Banki\control.json` néven. Ezeket és a service konfigurációját csak rendszergazda módosíthassa. A PowerShell végrehajtási házirendjének megfelelően engedélyezd/aláírással lásd el a helyi scriptet.

A webszolgáltatás külön, nem rendszergazdai fiókkal fusson, forráskód-olvasási és adatkönyvtár-írási NTFS jogosultsággal. A worker külön telepítőfiókja írhassa a repót, a webes virtuális környezetet, az adatokat, a mentéseket és statikus fájlokat, továbbá kapjon **csak a BankiWeb szolgáltatásra** lekérdezés/start/stop jogot a szolgáltatás ACL-jében. Mindkét fióknál szükséges a szolgáltatásként bejelentkezési jog. Ne LocalSystem vagy teljes rendszergazdai fiókkal kerüld meg a jogosultságbeállítást. Az ACL-ek és fiókok létrehozása egyszeri rendszergazdai telepítési feladat.

A Windows tűzfalon a HTTPS proxyt engedd át; a Waitress maradjon `127.0.0.1` címen. GitHub-hitelesítést a worker fiókjánál állíts be, interaktív ablak nélkül. A jelenlegi két helyi módosítást (`static/banki-logo.png`, `static/site.css`) a telepítendő ágon előbb commitolni vagy külön rendezni kell, különben a frissítés szándékosan megáll.

## Frissítés és helyreállítás

A folyamat: tiszta munkakönyvtár és ág ellenőrzése → fetch → fast-forward ellenőrzés → web leállítása → adatbázis és média mentése → ellenőrzött commit telepítése → zárolt függőségek → Django check → migrate → collectstatic → web indítása. A mentés a `backups` mappába kerül; legyen elég szabad hely és külön gépre másolt mentés. A környezeti titkok mentéséről külön gondoskodj.

A sikeres eredmény a parancs sikeres befejezését jelenti, **nem külső HTTP egészségellenőrzést**. Újraindítás után ellenőrizd a nyilvános oldalt is. Hiba esetén a részlegesen frissített alkalmazást nem indítja automatikusan: nézd meg a worker naplóját, javítsd a hibát, vagy állítsd vissza a korábbi commitot, az ahhoz tartozó függőségeket, adatbázist és médiát. Adatbázis-migráció után a puszta Git-visszaállítás nem elegendő.

A worker nem szakítja meg időkorláttal a teljes műveletet; a telepítő egy-egy alparancsra 30 percet enged. Ha a worker menet közben leáll, a `running` állapot szándékosan megmarad, hogy ne indulhasson automatikusan újabb telepítés. Kézi helyreállításkor előbb állítsd le a workert, ellenőrizd, hogy nincs tovább futó telepítő, állítsd helyre a webet, majd:

```sh
python manage.py shell -c "from school.models import ServerOperation; ServerOperation.objects.filter(pk=1).update(state='failed', result='Kézzel helyreállítva.')"
```

Ezután indítsd újra a workert. A worker kódját/függőségeit érintő telepítés után, befejezett művelet mellett, a worker külön környezetét is frissítsd, majd indítsd újra a worker szolgáltatást. A státuszlap csak az utolsó műveletet őrzi; az indítások naplója a worker szolgáltatásnaplójában van.

Források: [systemd szolgáltatások](https://freedesktop.org/software/systemd/man/latest/systemd.service.html), [Git pull és fast-forward](https://git-scm.com/docs/git-pull), [WinSW konfiguráció](https://github.com/winsw/winsw/blob/v3/docs/xml-config-file.md).
