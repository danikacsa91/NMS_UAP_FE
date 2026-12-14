# -*- coding: utf-8 -*-
"""
Tiszta Python RSA / X.509 segédkód az APK-aláíráshoz.

Azért van rá szükség, mert a `cryptography` csomag Androidra csak nehezen csomagolható.
Itt csak azt tudjuk, ami az APK Signature Scheme v2-höz kell:
  * PKCS#8 (vagy PKCS#1) RSA privát kulcs beolvasása PEM-ből
  * RSASSA-PKCS1-v1_5 + SHA-256 aláírás
  * új RSA-2048 kulcs + önaláírt X.509 tanúsítvány generálása
"""
import base64
import datetime
import hashlib
import math
import re
import secrets


class CryptoError(Exception):
    pass


# ----------------------------------------------------------------------------- DER írás
def _len(n):
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def _tlv(tag, content):
    return bytes([tag]) + _len(len(content)) + content


def _int(n):
    b = n.to_bytes(max(1, (n.bit_length() + 8) // 8), "big")  # mindig van hely az előjelbitnek
    return _tlv(0x02, b)


def _seq(*parts):
    return _tlv(0x30, b"".join(parts))


def _set(*parts):
    return _tlv(0x31, b"".join(parts))


def _oid(dotted):
    p = [int(x) for x in dotted.split(".")]
    out = bytearray([40 * p[0] + p[1]])
    for v in p[2:]:
        chunk = [v & 0x7F]
        v >>= 7
        while v:
            chunk.append(0x80 | (v & 0x7F))
            v >>= 7
        out += bytes(reversed(chunk))
    return _tlv(0x06, bytes(out))


def _bitstr(b):
    return _tlv(0x03, b"\x00" + b)


def _time(dt):
    if 1950 <= dt.year < 2050:
        return _tlv(0x17, dt.strftime("%y%m%d%H%M%SZ").encode())
    return _tlv(0x18, dt.strftime("%Y%m%d%H%M%SZ").encode())


_NULL = b"\x05\x00"
_RSA_ALG = _seq(_oid("1.2.840.113549.1.1.1"), _NULL)             # rsaEncryption
_SHA256_RSA_ALG = _seq(_oid("1.2.840.113549.1.1.11"), _NULL)     # sha256WithRSAEncryption
_SHA256_DIGESTINFO = bytes.fromhex("3031300d060960864801650304020105000420")


# ----------------------------------------------------------------------------- DER olvasás
def _read(der, pos=0):
    """(tag, tartalom_kezdete, tartalom_vége) – egyetlen TLV elem a pos-nál."""
    tag = der[pos]
    l = der[pos + 1]
    pos += 2
    if l & 0x80:
        n = l & 0x7F
        l = int.from_bytes(der[pos:pos + n], "big")
        pos += n
    if pos + l > len(der):
        raise CryptoError("Hibás DER szerkezet.")
    return tag, pos, pos + l


def _children(der, start, end):
    out = []
    while start < end:
        tag, s, e = _read(der, start)
        out.append((tag, s, e))
        start = e
    return out


def _int_val(der, s, e):
    return int.from_bytes(der[s:e], "big")


# ----------------------------------------------------------------------------- RSA kulcs
class RSAKey:
    def __init__(self, n, e, d):
        self.n, self.e, self.d = n, e, d
        self.k = (n.bit_length() + 7) // 8

    @property
    def spki_der(self):
        """SubjectPublicKeyInfo DER (ugyanaz, amit a cryptography is ad)."""
        return _seq(_RSA_ALG, _bitstr(_seq(_int(self.n), _int(self.e))))

    def sign(self, data):
        """RSASSA-PKCS1-v1_5, SHA-256."""
        t = _SHA256_DIGESTINFO + hashlib.sha256(data).digest()
        if self.k < len(t) + 11:
            raise CryptoError("Túl rövid RSA kulcs.")
        em = b"\x00\x01" + b"\xff" * (self.k - len(t) - 3) + b"\x00" + t
        s = pow(int.from_bytes(em, "big"), self.d, self.n)
        return s.to_bytes(self.k, "big")


def _pkcs1_to_key(der):
    tag, s, e = _read(der)
    if tag != 0x30:
        raise CryptoError("Hibás RSA privát kulcs.")
    ch = _children(der, s, e)
    if len(ch) < 4:
        raise CryptoError("Hibás RSA privát kulcs.")
    n, pub, d = (_int_val(der, *ch[i][1:]) for i in (1, 2, 3))
    return RSAKey(n, pub, d)


def _pkcs8_to_key(der):
    tag, s, e = _read(der)
    ch = _children(der, s, e)
    if tag != 0x30 or len(ch) < 3 or ch[2][0] != 0x04:
        raise CryptoError("Hibás PKCS#8 privát kulcs.")
    if _oid("1.2.840.113549.1.1.1") not in der[ch[1][1]:ch[1][2]]:
        raise CryptoError("A PEM kulcsnak és tanúsítványnak RSA típusúnak kell lennie.")
    return _pkcs1_to_key(der[ch[2][1]:ch[2][2]])


_PEM_RE = re.compile(r"-----BEGIN ([A-Z0-9 ]+)-----(.*?)-----END \1-----", re.S)


def parse_pem_blocks(data):
    text = data.decode("utf-8", "replace") if isinstance(data, (bytes, bytearray)) else data
    out = []
    for label, body in _PEM_RE.findall(text):
        try:
            out.append((label, base64.b64decode("".join(body.split()))))
        except Exception:
            raise CryptoError("Hibás base64 tartalom a PEM-ben (%s)." % label)
    return out


def load_key_and_cert(data):
    """PEM bájtok -> (RSAKey, tanúsítvány_DER). Hibánál CryptoError."""
    blocks = parse_pem_blocks(data)
    key = None
    cert = None
    for label, der in blocks:
        if label == "PRIVATE KEY" and key is None:
            key = _pkcs8_to_key(der)
        elif label == "RSA PRIVATE KEY" and key is None:
            key = _pkcs1_to_key(der)
        elif label == "ENCRYPTED PRIVATE KEY" or (label == "RSA PRIVATE KEY" and b"ENCRYPTED" in data):
            raise CryptoError("A privát kulcs jelszóval védett, jelszó nélküli PEM szükséges.")
        elif label == "CERTIFICATE" and cert is None:
            cert = der
    if key is None:
        raise CryptoError("Nem találok privát kulcsot a PEM-ben.")
    if cert is None:
        raise CryptoError("Hiányzik a tanúsítvány (CERTIFICATE) a PEM-ből.")
    if key.spki_der not in cert:
        raise CryptoError("A PEM-ben lévő privát kulcs és tanúsítvány nem tartozik össze.")
    return key, cert


# ----------------------------------------------------------------------------- kulcsgenerálás
_SMALL_PRIMES = [p for p in range(3, 2000) if all(p % q for q in range(2, int(p ** 0.5) + 1))]


def _is_prime(n, rounds=24):
    for p in _SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _gen_prime(bits, e):
    while True:
        c = secrets.randbits(bits) | (3 << (bits - 2)) | 1   # felső két bit 1 -> n biztosan 2*bits bites
        if math.gcd(c - 1, e) == 1 and _is_prime(c):
            return c


def _build_cert(key, cn, not_before, not_after, serial):
    name = _seq(_set(_seq(_oid("2.5.4.3"), _tlv(0x0C, cn.encode("utf-8")))))   # CN=UTF8String
    tbs = _seq(
        _tlv(0xA0, _int(2)),                 # v3
        _int(serial),
        _SHA256_RSA_ALG,
        name,
        _seq(_time(not_before), _time(not_after)),
        name,
        key.spki_der,
    )
    return _seq(tbs, _SHA256_RSA_ALG, _bitstr(key.sign(tbs)))


def generate_pem_bytes(cn="NMS APK pak-csere", bits=2048):
    """Új RSA kulcs + önaláírt tanúsítvány, PEM-ben (PKCS#8 privát kulcs + CERTIFICATE)."""
    e = 65537
    while True:
        p, q = _gen_prime(bits // 2, e), _gen_prime(bits // 2, e)
        if p == q:
            continue
        if p < q:
            p, q = q, p
        n = p * q
        if n.bit_length() != bits:
            continue
        lam = (p - 1) * (q - 1) // math.gcd(p - 1, q - 1)
        d = pow(e, -1, lam)
        break
    key = RSAKey(n, e, d)
    rsa_priv = _seq(_int(0), _int(n), _int(e), _int(d), _int(p), _int(q),
                    _int(d % (p - 1)), _int(d % (q - 1)), _int(pow(q, -1, p)))
    pkcs8 = _seq(_int(0), _RSA_ALG, _tlv(0x04, rsa_priv))
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    cert = _build_cert(key, cn, now - datetime.timedelta(days=1),
                       now + datetime.timedelta(days=365 * 30),
                       secrets.randbits(159) | (1 << 158))

    def pem(label, der):
        b = base64.b64encode(der).decode("ascii")
        return "-----BEGIN %s-----\n%s\n-----END %s-----\n" % (
            label, "\n".join(b[i:i + 64] for i in range(0, len(b), 64)), label)

    return (pem("PRIVATE KEY", pkcs8) + pem("CERTIFICATE", cert)).encode("ascii")
