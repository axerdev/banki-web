# Bánki Donát | Webes arculati útmutató

A honlap karakterét a Georgia nagy címei és a mélykék felületen használt arany jelzések adják. Az osztályoldalon az órarend gombja kapja a legerősebb hangsúlyt. A felvételi oldalon a képzés neve vezeti a tekintetet, a típus és az időtartam másodlagos adat.

| Szín | Kód | Feladat |
|---|---|---|
| Mélykék | #19374A | Címsáv, elsődleges gomb, táblázat fejléce |
| Arany | #EFBD51 | Aktív menüpont aláhúzása, kiemelt művelet mélykék felirattal |
| Világos arany | #FFF1CF | Kiemelt adat és kártya háttere |
| Rozsdabarna | #9A401F | Világos alapon rövid kiemelés, interaktív állapot |
| Papír és fehér | #F6F4EE / #FFFFFF | Oldalháttér és rajta a tartalmi felületek |
| Szöveg és kísérőszöveg | #283944 / #54636B | Törzsszöveg, magyarázat, dátum |
| Elválasztó | #D7D9D5 | Finom vonal és kártyakeret |

## Tipográfia

A címsorok Georgia betűvel jelennek meg, tartalékuk a Times New Roman. A menü, az űrlap és a törzsszöveg Arial, majd Helvetica betűt használ. A törzsszöveg alapmérete 17 px, sortávolsága 1,6. Az aloldali főcím 34–54 px között igazodik a szélességhez. Hosszú intézményi bekezdésnél tartsd a sort nagyjából 60–80 karakteren belül.

## Logó és képek

A fejléc az eredeti static/banki-logo.png fájlt használja fehér felületen, aránytartóan. Asztali nézetben 100 × 100 px, kisebb képernyőn 76 × 76 px a keret. Az osztályképet teljes képaránnyal jelenítsd meg, hogy a szélen álló diákok is láthatók legyenek.

## Elrendezés és kiemelés

Egy oldalon egy főcímet használj. Az arany a fontos döntési pontokat jelölje. Világos háttéren vonalként vagy kitöltésként alkalmazd, a gomb felirata legyen mélykék. Szöveges linknél aláhúzással vagy nyíllal is mutasd, hogy kattintható. A billentyűzetes fókusz keretét őrizd meg.

Az Iskolánkról oldal három belépési pontja egy sorban összehasonlítható. A Kapcsolat oldalon külön egység a cím, a telefon és az e-mail. 800 px alatt ezek egy oszlopba rendeződnek. Az osztályoldalon az órarend és az eredmények a nagy kép előtt érhetők el.

## Fejlesztői megfigyelés

A static/site.css több rétegben határozza meg az arculatot. A későbbi szabályok felülírják a korábbi bordó kiemelést. Új komponensnél a --ink, --highlight, --highlight-soft és --accent változókat használd, így egy későbbi színváltás következetesen végigvezethető.
