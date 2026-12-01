# Források és mellékelt összetevők

Az iskolai kezdőtartalom ellenőrzésének dátuma 2026. december 1.

- Iskola: https://bankis.hu/
- Történet: https://bankis.hu/iskolank-tortenete/
- Korábbi felvételi anyag: https://bankis.hu/wp-content/uploads/2025/09/felvtaj2627.pdf
- Alapképek: https://bankis.hu/wp-content/uploads/2022/12/banner1.png ; banner2.png ; banner3.png. A projekt `assets/school/` mappájában helyi JPEG-példányok vannak. A képek az iskolai forrásból származnak; nem generált fényképek.

## Az éles oldal kezdőtartalma

- [Oktatói névsor](https://bankis.hu/tanaraink/) – a nyilvános táblázat nevei, tantárgyai és feladatai az `assets/school/tanarok.csv` fájlban.
- [Felvételi tájékoztató](https://bankis.hu/indulo-kepzeseink/) – a táblázat 2027. február 22-i jelentkezési határidejű képzései és a 2026. őszi nyílt napok.
- [Osztálygaléria](https://bankis.hu/tanuloink/) – a 2025/2026-os tanév 25 képe az eredeti fájlnévvel. Forrásmappa: `https://bankis.hu/wp-content/gallery/iskolank-tanuloi-2025-2026-tanevben/`.
- A 2026/2027-es tanév osztályjelzéseit az [elsősavató](https://bankis.hu/2026/10/02/elsosavato-jo-hangulatban/), a [veszprémi színházlátogatás](https://bankis.hu/2026/11/26/szinhazban-voltunk/) és a [szeptemberi sportbeszámoló](https://bankis.hu/2026/09/10/viki-ismet-remekelt-sportloveszetben/) közli.
- A hírek helyi változatai rövid összefoglalók. Az eredeti cikk URL-je és közlési napja minden rekordnál szerepel az `assets/school/bankis.json` fájlban, a hír adatlapja is az eredeti cikkre mutat.

| Helyi galériafájl | A bankis.hu eredeti képe |
|---|---|
| regi-iskola.jpg | [Korábbi iskolaépület](https://bankis.hu/wp-content/uploads/2024/01/korbbi-iskola-300x202.jpg) |
| uvegcsiszolok.jpg | [Üvegcsiszoló osztály](https://bankis.hu/wp-content/uploads/2024/01/uvegcsiszolok.jpg) |
| 11c-szinhaz.jpg | [Veszprémi színházlátogatás](https://bankis.hu/wp-content/uploads/2026/11/Szinhazban-voltunk.-4-1536x709.jpeg) |
| budapest.jpg | [Budapesti színházlátogatás](https://bankis.hu/wp-content/uploads/2026/11/01-1.jpg) |
| nyelviverseny.jpg | [Nyelvi verseny](https://bankis.hu/wp-content/uploads/2026/11/nyelviverseny-40-1536x864.jpg) |
| palyaorientacio.jpg | [Pályaorientáció](https://bankis.hu/wp-content/uploads/2026/11/palyaorientacisonap-11-1536x691.jpg) |
| elsosavato.jpg | [Elsősavató](https://bankis.hu/wp-content/uploads/2026/10/MG_7577-1536x1024.jpg) |
| nemetora.jpg | [Németnyelvi projekt](https://bankis.hu/wp-content/uploads/2026/11/01.jpg) |

## Technikai összetevők

PDF.js 6.5.438: https://github.com/mozilla/pdf.js és az npm `pdfjs-dist` kiadása. A letöltő az npm SHA-512 integritását ellenőrzi. A mellékelt csomag saját LICENSE- és betűkészlet-licencfájljait megőrizzük a `static/vendor/pdfjs/` alatt.

Technikai dokumentáció:

- https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
- https://docs.pylonsproject.org/projects/waitress/en/stable/
- https://caddyserver.com/docs/install
- https://caddyserver.com/docs/automatic-https
- https://caddyserver.com/docs/caddyfile/directives/reverse_proxy

Az intézményi képek további felhasználását és a tanulói képek közzétételét az iskola rendezze. A fejlesztési csomagban szereplő jogi szövegek helyőrzők.
