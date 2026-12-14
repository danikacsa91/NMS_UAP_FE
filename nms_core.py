#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NMS APK pak-csere – a feldolgozó mag (GUI nélkül, Androidon és PC-n is fut).
Az eredeti NMS_UAPFE.py logikája; az aláírás tiszta Pythonban megy (nms_crypto.py),
ezért nincs szükség a `cryptography` csomagra.
"""
import datetime
import hashlib
import os
import queue
import shutil
import struct
import sys
import threading
import time
import traceback
import zipfile
import zlib

from nms_crypto import CryptoError, RSAKey, generate_pem_bytes as _gen_pem, load_key_and_cert

APP_TITLE = "NMS Unofficial Android Port Fordító Eszköz"
DEFAULT_ENTRY = "IOSBANKS/NMSARC.Language.pak"

FIXED_PEM = """
-----BEGIN PRIVATE KEY-----
MIIEvwIBADANBgkqhkiG9w0BAQEFAASCBKkwggSlAgEAAoIBAQDeMVKpuuu3ypJV
PDRWgbJugLqlYiylXqllxq4vZyPqSG05nIP7+E9gTQwc2a9iNjkv9xSI9JJuZniA
yKbqKj6I992nHD5KB374960u1u7XfPJn0med1bEEoz81uEuJf2P3HFlHQyFXH3bd
4QDuXzVTfuW+9asPbywwLel2dhPh9tLGU5YbDRtcpsk3Ea1PuhnLqgWpI5f/DXSn
8syhmHOWTZ2XvV8Kj9XbFHics9vmaF2zqHjA/odHV/xCNTVD3kk3LbouZ7OUbNvK
bRR9oAJyAL4F8Q8UzOcS/uYN1MPxbmAxGE7reYVo86yIpvWBneqoL949Uw/3aDrZ
/C+m3QzRAgMBAAECggEAE4Kooj9hf/4ZX/ZzsN4eB5nL8EZdt3Gt/A74b/1YobOV
Zh5dV1lEL9qw6ks4UGGEuQNmeeliS3zTYcxjHiNY4jJEDaH4KD9edPv1Al/PxJVA
oqdoZZ6EUKA8pmA8WPwzw3Jpg02DCae5VzdXaEo5uc8ZQaDh0e7U2WNjev1YUDPw
Nt4Jx0YQTonsOIlLrYyYLHhefD33Rm1FQI9FCEA8/o1YwtHqNcpeRhV8nlRDt+T9
L6pFhVsUwsksXtQnh/Jaebzgbxje7RtzUYVHibXib2essn0+dW8ayyegOm10WKjt
RIfggvaJO7b6uzI9P4Bt588/uluk0j/lE1oB/km8hwKBgQD0guysUbRccnm08GHR
HLuPdDlaSaE1W4VOYC+mZRCWXruc9eHOXtYab3qXhLNsUbaqa/BEulwqIusiGP0m
MDD90XmNQYU6U+UONFCxXLfyb9x8Z0Qw2BgUAvWcOw91xfkLnGt2ybxiOouOnHuK
K2FFpyW3nUXwkNgLPCJZIfaH+wKBgQDoofCjTsvlo6AbWeLYHi5KPDn8S8KOAOMG
cx8Ixdqb/1tVdDnEGaCqi3DnV96/2iGL2tSCiFFi6LhIlkPPLG8JR3AmUypMdxV8
5CSNWHoEW61J+vDIJGj5xWuLQkmVcrLKSDUPoUWWbD7JtVaXIqXw7O8tf3VEryLN
4nYipavoowKBgQDwhenzCNx3JFT83Iocfjsyvo28dzmRl1nm4098S2apxL6hhG5/
52KN1qOtcOhe4XLi6hMMSJZpDLhoblR3wGgxBmKfxZgc7HIiKuxFzINWhRtLdPnr
YmctKEwbRy3KGNkHxvMfgwtBRX4K53vPSyUAs4+ys48dOh6LzrerHnG5CQKBgQCz
93O+IttCUA8wmZ0QLGkLLQR+1e0xBiabervrgYTZYfc6aKu3tUvCJBW4IxZDvXBu
TWBRizvLFNZb8UOMJofP2eA9BeGXPhj1gVl1r5jVfkbVELjtXJ2JfNzx4toiL5V5
P9ssuEqpUBxS12KhkUBm3iU6QXxrIkH+nM9fhmMzmQKBgQCFXvrs/giivtIoBnZy
+PtiHp621YrcVrfwhGJMTDwjcf9eUq+TTPGhF/tyoc/p1hEt/FjYplJ67zPl0I0f
fwSOSMeO0iwoVrGzUeBOqIj/PR+ZN6YW5JviBYibUVZ2tGZXTY2krInU/cOb92Et
l9r2gaJdWDo8d+rTNMsMClxm6w==
-----END PRIVATE KEY-----
-----BEGIN CERTIFICATE-----
MIICxjCCAa6gAwIBAgIUci+zC/yr3O/pJ0TOcxsHG5QZRigwDQYJKoZIhvcNAQEL
BQAwHDEaMBgGA1UEAwwRTk1TIEFQSyBwYWstY3NlcmUwIBcNMjYxMjAzMTMxMzIz
WhgPMjA1NjExMjYxMzEzMjNaMBwxGjAYBgNVBAMMEU5NUyBBUEsgcGFrLWNzZXJl
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA3jFSqbrrt8qSVTw0VoGy
boC6pWIspV6pZcauL2cj6khtOZyD+/hPYE0MHNmvYjY5L/cUiPSSbmZ4gMim6io+
iPfdpxw+Sgd++PetLtbu13zyZ9JnndWxBKM/NbhLiX9j9xxZR0MhVx923eEA7l81
U37lvvWrD28sMC3pdnYT4fbSxlOWGw0bXKbJNxGtT7oZy6oFqSOX/w10p/LMoZhz
lk2dl71fCo/V2xR4nLPb5mhds6h4wP6HR1f8QjU1Q95JNy26LmezlGzbym0UfaAC
cgC+BfEPFMznEv7mDdTD8W5gMRhO63mFaPOsiKb1gZ3qqC/ePVMP92g62fwvpt0M
0QIDAQABMA0GCSqGSIb3DQEBCwUAA4IBAQB6Zem9wYm8PwW0C08YOk887TfdhiJU
zOeOFh9fDfsLSqJoWncktzNmgR5R5QNHZMI8G+6IeM8mldVVLKkWc9X3zyKCwejy
vtZ05XkflZvz7X9jE/EqGowAN+7Q0TV4p9cZKRgAjXhE+LRpdSFp8iBs7vz405i8
iix5D9i/SvvITXGwdQWY3SgRA5yZ8Npj917IRZtfJusUaXMrib6q1ySEG81bStaH
U5EFUbNaNReigbc/g219kAfHb1GTO2iFk8Kbd1JHKku0JMQai2JyGpO5CaxKtklm
8MzHFfbLHGN1qPsUc4C9o7HfNqt3Qq70MaVJGjItScbgpoqIvYvJKqlV
-----END CERTIFICATE-----
""".strip()

LFH_SIG = 0x04034B50
CDH_SIG = 0x02014B50
EOCD_SIG = 0x06054B50
CHUNK = 8 * 1024 * 1024
LIMIT = 0xFFFFFFFF
SIG_SUFFIXES = (".sf", ".rsa", ".dsa", ".ec")


class ToolError(Exception):
    """Felhasználónak szóló, érthető hiba."""


# ----------------------------------------------------------------------------------------
# ZIP-átírás: pak csere Store módban + igazítás
# ----------------------------------------------------------------------------------------
def _is_signature(name):
    n = name.lower()
    if not n.startswith("meta-inf/") or n.count("/") != 1:
        return False
    return n == "meta-inf/manifest.mf" or n.endswith(SIG_SUFFIXES)


def _alignment_for(name, stored):
    if not stored:
        return 1
    return 4096 if name.lower().endswith(".so") else 4


def _padding_extra(offset, name_len, align):
    pad = (-(offset + 30 + name_len)) % align
    if pad == 0:
        return b""
    while pad < 6:  # zipalign-féle extra mező (0xD935): legalább 6 bájt
        pad += align
    return struct.pack("<HHH", 0xD935, pad - 4, align) + b"\0" * (pad - 6)


def _file_crc(path, progress=None):
    crc = 0
    size = os.path.getsize(path)
    done = 0
    with open(path, "rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            crc = zlib.crc32(b, crc)
            done += len(b)
            if progress:
                progress(done / max(size, 1))
    return crc & 0xFFFFFFFF


def rewrite_apk(src_path, pak_path, out_path, entry_suffix, log, progress):
    """Az APK átírása: a pak cseréje (Store), igazítás, régi aláírás kivétele."""
    with zipfile.ZipFile(src_path) as z:
        infos = z.infolist()

    suffix = entry_suffix.replace("\\", "/")
    targets = [i for i in infos if i.filename.replace("\\", "/").endswith(suffix)]
    if len(targets) == 0:
        raise ToolError("Az APK-ban nem találom ezt a fájlt: %s\n"
                        "Biztos, hogy a megfelelő (No Man's Sky iOS-port) APK-t választottad?" % suffix)
    if len(targets) > 1:
        raise ToolError("Az APK-ban több fájl is illik erre: %s (%d db)." % (suffix, len(targets)))
    target = targets[0]
    log("Cserélt bejegyzés: %s" % target.filename)

    new_size = os.path.getsize(pak_path)
    if new_size >= LIMIT:
        raise ToolError("A pak túl nagy (ZIP64 nem támogatott).")
    log("Új pak CRC számítása...")
    new_crc = _file_crc(pak_path)
    log("Új pak: %d bájt, CRC %08X" % (new_size, new_crc))

    total_bytes = sum(i.compress_size for i in infos if i is not target) + new_size
    written = 0
    central = []
    stripped = 0
    last_report = 0.0

    def report():
        nonlocal last_report
        now = time.time()
        if now - last_report > 0.1:
            last_report = now
            progress(min(written / max(total_bytes, 1), 1.0))

    with open(src_path, "rb") as fin, open(out_path, "wb") as fout:
        for info in infos:
            if _is_signature(info.filename):
                stripped += 1
                continue
            if info.compress_size >= LIMIT or info.file_size >= LIMIT or info.header_offset >= LIMIT:
                raise ToolError("ZIP64-es bejegyzést találtam (%s), ezt a program nem kezeli." % info.filename)

            fin.seek(info.header_offset)
            sig, _v, _fl, _m, mtime, mdate, _c, _cs, _us, nlen, elen = struct.unpack(
                "<IHHHHHIIIHH", fin.read(30))
            if sig != LFH_SIG:
                raise ToolError("Hibás helyi fejléc ennél a bejegyzésnél: %s" % info.filename)
            name = fin.read(nlen)
            data_start = info.header_offset + 30 + nlen + elen

            is_target = info is target
            method = 0 if is_target else info.compress_type
            if is_target:
                csize = usize = new_size
                crc = new_crc
            else:
                csize, usize, crc = info.compress_size, info.file_size, info.CRC
            flags = info.flag_bits & ~0x08  # nincs adatleíró: a méretek a fejlécben vannak
            vneed = max(info.extract_version, 10)

            offset = fout.tell()
            if offset >= LIMIT:
                raise ToolError("A kimenet túllépte a 4 GiB-ot (ZIP64 nem támogatott).")
            extra = _padding_extra(offset, nlen, _alignment_for(info.filename, method == 0))
            fout.write(struct.pack("<IHHHHHIIIHH", LFH_SIG, vneed, flags, method, mtime, mdate,
                                   crc, csize, usize, nlen, len(extra)))
            fout.write(name)
            fout.write(extra)

            if is_target:
                with open(pak_path, "rb") as fp:
                    left = new_size
                    while left > 0:
                        b = fp.read(min(CHUNK, left))
                        if not b:
                            raise ToolError("Váratlanul véget ért a pak fájl.")
                        fout.write(b)
                        left -= len(b)
                        written += len(b)
                        report()
            else:
                fin.seek(data_start)
                left = csize
                while left > 0:
                    b = fin.read(min(CHUNK, left))
                    if not b:
                        raise ToolError("Váratlanul véget ért az APK (sérült fájl?).")
                    fout.write(b)
                    left -= len(b)
                    written += len(b)
                    report()

            vmade = (info.create_system << 8) | info.create_version
            central.append((vmade, vneed, flags, method, mtime, mdate, crc, csize, usize,
                            info.comment, info.internal_attr, info.external_attr, offset, name))

        cd_off = fout.tell()
        for (vmade, vneed, flags, method, mtime, mdate, crc, csize, usize,
             comment, iattr, eattr, offset, name) in central:
            fout.write(struct.pack("<IHHHHHHIIIHHHHHII", CDH_SIG, vmade, vneed, flags, method, mtime,
                                   mdate, crc, csize, usize, len(name), 0, len(comment), 0,
                                   iattr, eattr, offset))
            fout.write(name)
            fout.write(comment)
        cd_size = fout.tell() - cd_off
        if len(central) >= 0xFFFF or cd_off >= LIMIT:
            raise ToolError("Túl sok bejegyzés vagy túl nagy fájl (ZIP64 nem támogatott).")
        fout.write(struct.pack("<IHHHHIIH", EOCD_SIG, 0, 0, len(central), len(central), cd_size, cd_off, 0))

    progress(1.0)
    if stripped:
        log("Régi aláírás-fájlok kivéve: %d" % stripped)

    # ellenőrzés: a pak Store-e, és az igazítás rendben van-e
    with zipfile.ZipFile(out_path) as z:
        t = [i for i in z.infolist() if i.filename.replace("\\", "/").endswith(suffix)][0]
        ok = (t.compress_type == zipfile.ZIP_STORED and t.file_size == new_size
              and t.compress_size == new_size and t.CRC == new_crc)
        rossz = 0
        with open(out_path, "rb") as f:
            for i in z.infolist():
                if i.compress_type != zipfile.ZIP_STORED or i.filename.endswith("/"):
                    continue
                f.seek(i.header_offset + 26)
                nl, el = struct.unpack("<HH", f.read(4))
                if (i.header_offset + 30 + nl + el) % _alignment_for(i.filename, True) != 0:
                    rossz += 1
    log("A pak módszere az új APK-ban: %s" % ("Store (rendben)" if t.compress_type == zipfile.ZIP_STORED
                                              else "NEM Store!"))
    log("Rosszul igazított tömörítetlen bejegyzés: %d" % rossz)
    if not ok or rossz:
        raise ToolError("Az ellenőrzés nem sikerült, a kimenet nem használható.")


# ----------------------------------------------------------------------------------------
# APK aláírás (APK Signature Scheme v2): beépített fix vagy egyedi PEM kulccsal
# ----------------------------------------------------------------------------------------
def generate_pem_bytes():
    return _gen_pem(cn="NMS APK pak-csere")


def load_pem_bytes(data, source_desc, log):
    try:
        key, cert = load_key_and_cert(data)
    except CryptoError as e:
        raise ToolError("%s (%s)" % (e, source_desc))
    log("Aláíró kulcs betöltve: %s" % source_desc)
    return key, cert


def _lp(b):
    return struct.pack("<I", len(b)) + b


def sign_apk_v2(apk_path, key, cert, log, progress):
    size = os.path.getsize(apk_path)
    with open(apk_path, "r+b") as f:
        # EOCD megkeresése
        tail_len = min(size, 65536 + 22)
        f.seek(size - tail_len)
        tail = f.read(tail_len)
        idx = tail.rfind(struct.pack("<I", EOCD_SIG))
        if idx < 0:
            raise ToolError("Nem találom a ZIP végét az aláíráshoz.")
        eocd_off = size - tail_len + idx
        eocd = bytearray(tail[idx:])
        cd_size, cd_off = struct.unpack_from("<II", eocd, 12)
        if cd_off + cd_size != eocd_off:
            raise ToolError("Váratlan ZIP-szerkezet (már aláírt APK?).")

        # tartalom-hash: 1 MiB-os darabok, 3 szakaszra bontva
        sections = [(0, cd_off), (cd_off, eocd_off), (eocd_off, size)]
        digests = []
        done = 0
        last_report = 0.0
        for start, end in sections:
            pos = start
            while pos < end:
                n = min(1 << 20, end - pos)
                f.seek(pos)
                data = f.read(n)
                digests.append(hashlib.sha256(b"\xa5" + struct.pack("<I", n) + data).digest())
                pos += n
                done += n
                now = time.time()
                if now - last_report > 0.1:
                    last_report = now
                    progress(done / max(size, 1))
        progress(1.0)
        top = hashlib.sha256(b"\x5a" + struct.pack("<I", len(digests)) + b"".join(digests)).digest()

        # aláírandó adat
        ALGO = 0x0103  # RSASSA-PKCS1-v1_5, SHA2-256
        digests_seq = _lp(_lp(struct.pack("<I", ALGO) + _lp(top)))
        certs_seq = _lp(_lp(cert))
        signed_data = digests_seq + certs_seq + _lp(b"")
        signature = key.sign(signed_data)
        signatures_seq = _lp(_lp(struct.pack("<I", ALGO) + _lp(signature)))
        pubkey = key.spki_der
        signer = _lp(signed_data) + signatures_seq + _lp(pubkey)
        v2_value = _lp(_lp(signer))

        pair = struct.pack("<QI", 4 + len(v2_value), 0x7109871A) + v2_value
        block_len = len(pair) + 8 + 16
        block = struct.pack("<Q", block_len) + pair + struct.pack("<Q", block_len) + b"APK Sig Block 42"

        new_cd_off = cd_off + len(block)
        if new_cd_off >= LIMIT:
            raise ToolError("Az aláírt APK túllépné a 4 GiB-ot (ZIP64 nem támogatott).")
        f.seek(cd_off)
        cd_bytes = f.read(cd_size)
        struct.pack_into("<I", eocd, 16, new_cd_off)
        f.seek(cd_off)
        f.truncate(cd_off)
        f.write(block)
        f.write(cd_bytes)
        f.write(bytes(eocd))
    log("Aláírás kész (APK Signature Scheme v2).")


# ----------------------------------------------------------------------------------------
# Teljes folyamat
# ----------------------------------------------------------------------------------------
def process(apk, pak, out, sign, log, progress, entry_suffix=DEFAULT_ENTRY, pem_path=None):
    if not os.path.isfile(apk):
        raise ToolError("Nem találom az APK-t: %s" % apk)
    if not os.path.isfile(pak):
        raise ToolError("Nem találom a pak fájlt: %s" % pak)
    if not out:
        raise ToolError("Add meg a kimeneti APK nevét.")
    if os.path.abspath(apk) == os.path.abspath(out):
        raise ToolError("A kimenet nem lehet ugyanaz a fájl, mint a bemeneti APK.")
    if not zipfile.is_zipfile(apk):
        raise ToolError("Ez nem APK/ZIP fájl: %s" % apk)

    out_dir = os.path.dirname(os.path.abspath(out))
    need = os.path.getsize(apk) + os.path.getsize(pak) + 200 * 1024 * 1024
    free = shutil.disk_usage(out_dir).free
    if free < need:
        raise ToolError("Nincs elég szabad hely a kimeneti meghajtón: kell kb. %d MB, van %d MB."
                        % (need // 2**20, free // 2**20))

    tmp = out + ".tmp"
    sign_share = 0.4 if sign else 0.0
    key = cert = None
    try:
        if sign:
            if pem_path:
                if not os.path.isfile(pem_path):
                    raise ToolError("Nem találom a megadott PEM fájlt: %s" % pem_path)
                with open(pem_path, "rb") as f:
                    key, cert = load_pem_bytes(f.read(), pem_path, log)
            else:
                fixed = FIXED_PEM.strip()
                if not fixed:
                    raise ToolError(
                        "Nincs beépített fix PEM kulcs a programban!\n\n"
                        "Másold be a kulcs+tanúsítvány szövegét a fájl elején lévő FIXED_PEM "
                        "változóba (generálás: python nms_apk_pak_csere.py --general-pem), "
                        "vagy kapcsold be a Haladó módot és válassz/generálj saját PEM fájlt."
                    )
                key, cert = load_pem_bytes(fixed.encode("utf-8"), "beépített fix kulcs", log)

        log("APK átírása (pak csere, Store, igazítás)...")
        rewrite_apk(apk, pak, tmp, entry_suffix, log,
                    lambda fr: progress(fr * (1 - sign_share), "APK átírása"))
        if sign:
            log("Aláírás (tartalom-hash számítás, ez eltarthat egy ideig)...")
            sign_apk_v2(tmp, key, cert, log,
                        lambda fr: progress((1 - sign_share) + fr * sign_share, "Aláírás"))
        if os.path.exists(out):
            os.remove(out)
        os.replace(tmp, out)
    except BaseException:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise
    progress(1.0, "Kész")
    log("KÉSZ: %s" % out)
    if sign:
        log("Ha az előző verzió is ugyanazzal a kulccsal volt aláírva, simán frissíthető "
            "(ha korábban más kulcs vagy az eredeti játék volt fent, előbb töröld a régit).")
    else:
        log("Az APK nincs aláírva: telepítés előtt alá kell írni.")
