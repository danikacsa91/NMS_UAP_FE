# NMS Fordító – Android változat

Az `NMS_UAPFE.py` Android-portja. Ugyanazt csinálja: egy APK-ban kicseréli a nyelvi `.pak` fájlt
(Store módban, zipalign-szerű igazítással), majd APK Signature Scheme v2 aláírást ad az eredménynek
(beépített fix kulccsal, vagy Haladó módban saját / újonnan generált PEM-mel).

## Fájlok
- `main.py` – Kivy felület (ez az Android app)
- `nms_core.py` – az eredeti program feldolgozó logikája (GUI nélkül)
- `nms_crypto.py` – tiszta Python RSA/X.509 aláírás (a `cryptography` csomag helyett, mert az Androidra nehezen csomagolható)
- `buildozer.spec` – az APK build beállításai
- `.github/workflows/build-apk.yml` – automatikus APK-build GitHubon

## APK-t építeni (a legegyszerűbb: GitHub Actions, semmit nem kell telepíteni)
1. Hozz létre egy új (akár privát) GitHub repót, és töltsd fel ide az összes fájlt (a `.github` mappával együtt).
2. Repó → **Actions** fül → **APK build** → **Run workflow**. Az első build kb. 20–40 perc, a későbbiek gyorsabbak.
3. Ha lefutott, a futás oldalán az **Artifacts** alatt letöltheted az `nms-fordito-apk` csomagot; benne van az `.apk`.
4. Másold a telefonra és telepítsd (engedélyezned kell az ismeretlen forrásból való telepítést).

Linuxon helyben is megy: `pip install buildozer cython`, majd a projektmappában `buildozer android debug`.

## Használat a telefonon
1. Első indításkor az app a „Minden fájl kezelése” jogot kéri (Android 11+): engedélyezd, és lépj vissza.
2. Válaszd ki az APK-t és a PAK-ot (a kimenet neve automatikusan `<apk>_magyar.apk`, átírható).
3. **Indítás.** Közben tartsd előtérben az appot (a képernyő nem kapcsol le). A kész APK a megadott helyen lesz;
   telepítéshez nyisd meg a fájlkezelőben.

## Tudnivalók
- A feldolgozáshoz kell szabad hely: kb. az APK mérete + a PAK + 200 MB.
- A 4 GiB feletti (ZIP64) APK-t – az eredeti programhoz hasonlóan – ez sem kezeli.
- Ha a telefonon már fent van a játék más aláírással, telepítés előtt töröld a régit (ez az eredetinél is így volt).
