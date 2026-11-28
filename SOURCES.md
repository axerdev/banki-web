# Források és mellékelt összetevők

Ellenőrzési dátum: 2026. november 25.

- Iskola: https://bankis.hu/
- Történet: https://bankis.hu/iskolank-tortenete/
- Korábbi felvételi anyag: https://bankis.hu/wp-content/uploads/2025/09/felvtaj2627.pdf
- Alapképek: https://bankis.hu/wp-content/uploads/2022/12/banner1.png ; banner2.png ; banner3.png. A projekt `assets/school/` mappájában helyi JPEG-példányok vannak. A képek az iskolai forrásból származnak; nem generált fényképek.

A történet rövid összefoglaló. Az előkészített képzések piszkozatok, az aktuális indulást az iskola igazolja. A teljes tanári névsor, tanulói adatok, jubileumi könyv és hírarchívum nem lett átmásolva. A nyilvános WordPress-lekérdezés hozzáférési hibát adott; a helyi XML + uploads import használható.

PDF.js 6.5.438: https://github.com/mozilla/pdf.js és az npm `pdfjs-dist` kiadása. A letöltő az npm SHA-512 integritását ellenőrzi. A mellékelt csomag saját LICENSE- és betűkészlet-licencfájljait megőrizzük a `static/vendor/pdfjs/` alatt.

Technikai dokumentáció:

- https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
- https://docs.pylonsproject.org/projects/waitress/en/stable/
- https://caddyserver.com/docs/install
- https://caddyserver.com/docs/automatic-https
- https://caddyserver.com/docs/caddyfile/directives/reverse_proxy

Az intézményi képek további felhasználását és a tanulói képek közzétételét az iskola rendezze. A fejlesztési csomagban szereplő jogi szövegek helyőrzők.
