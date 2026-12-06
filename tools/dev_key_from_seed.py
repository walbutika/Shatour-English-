#!/usr/bin/env python3
"""Make the DEVELOPMENT signing key from a secret phrase, inside the build only.

  ANDROID_DEV_KEY_SEED='...' python3 tools/dev_key_from_seed.py OUT.keystore

Why: the owner types one secret phrase into GitHub (Settings -> Secrets -> Actions). Every build turns that phrase
into exactly the same RSA key and certificate, so each new test APK installs over the previous one and keeps the
child's progress. The key itself never exists in the repository, in a chat, in a log or in an artifact: it is made
in the build machine's memory, written to ~/.android/debug.keystore for Gradle, and thrown away with the machine.
Only the certificate's SHA-256 fingerprint (public information) is printed.

This is for development builds only. A production (Play Store) key will be created separately and kept offline.
"""
import os, sys, hmac, hashlib, datetime
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.serialization import pkcs12

class DRBG:
    """HMAC-DRBG (SHA-256), seeded only from the secret phrase: same phrase -> same numbers."""
    def __init__(self, seed: bytes):
        self.K, self.V = b'\0' * 32, b'\1' * 32; self._update(seed)
    def _update(self, data=b''):
        self.K = hmac.new(self.K, self.V + b'\0' + data, hashlib.sha256).digest(); self.V = hmac.new(self.K, self.V, hashlib.sha256).digest()
        if data: self.K = hmac.new(self.K, self.V + b'\1' + data, hashlib.sha256).digest(); self.V = hmac.new(self.K, self.V, hashlib.sha256).digest()
    def bytes(self, n):
        out = b''
        while len(out) < n: self.V = hmac.new(self.K, self.V, hashlib.sha256).digest(); out += self.V
        self._update(); return out[:n]
    def int(self, bits): return int.from_bytes(self.bytes((bits + 7) // 8), 'big') >> (8 * ((bits + 7) // 8) - bits)

SMALL = [p for p in range(3, 2000, 2) if all(p % q for q in range(3, int(p ** .5) + 1, 2))]
def probably_prime(n, rnd):
    if any(n % p == 0 for p in SMALL): return n in SMALL
    d, r = n - 1, 0
    while d % 2 == 0: d //= 2; r += 1
    for _ in range(40):
        a = 2 + rnd.int(n.bit_length() - 1) % (n - 3); x = pow(a, d, n)
        if x in (1, n - 1): continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1: break
        else: return False
    return True
def prime(bits, rnd, e):
    while True:
        c = rnd.int(bits) | (3 << (bits - 2)) | 1
        if (c - 1) % e and probably_prime(c, rnd): return c

def key_from_seed(seed: str):
    rnd = DRBG(hashlib.sha256(b'shatour-dev-signing-v1\0' + seed.encode()).digest())
    e = 65537; p = prime(1024, rnd, e); q = prime(1024, rnd, e)
    while q == p: q = prime(1024, rnd, e)
    if p < q: p, q = q, p
    n = p * q; d = pow(e, -1, (p - 1) * (q - 1))
    priv = rsa.RSAPrivateNumbers(p, q, d, rsa.rsa_crt_dmp1(d, p), rsa.rsa_crt_dmq1(d, q), rsa.rsa_crt_iqmp(p, q), rsa.RSAPublicNumbers(e, n)).private_key()
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Shatour English development'), x509.NameAttribute(NameOID.ORGANIZATION_NAME, 'JAWNA Studios (development only)')])
    serial = int.from_bytes(hashlib.sha256(str(n).encode()).digest()[:16], 'big') >> 1
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(priv.public_key()).serial_number(serial)
            .not_valid_before(datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)).not_valid_after(datetime.datetime(2056, 1, 1, tzinfo=datetime.timezone.utc))
            .sign(priv, hashes.SHA256()))   # RSA PKCS#1 v1.5 signatures are deterministic -> identical certificate every time
    return priv, cert

def main():
    seed = os.environ.get('ANDROID_DEV_KEY_SEED', '')
    if len(seed.strip()) < 20: sys.exit('ANDROID_DEV_KEY_SEED must be set and at least 20 characters long (use 5 or more random words).')
    priv, cert = key_from_seed(seed.strip())
    out = sys.argv[1]
    data = pkcs12.serialize_key_and_certificates(b'androiddebugkey', priv, cert, None, serialization.BestAvailableEncryption(b'android'))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'wb') as f: f.write(data)
    fp = cert.fingerprint(hashes.SHA256()).hex(':').upper()
    print('Development signing certificate SHA-256: ' + fp)
    exp = os.environ.get('EXPECTED_CERT_SHA256', '').strip().upper()
    if exp and exp != fp:
        os.remove(out)
        sys.exit('STOP: this phrase makes a DIFFERENT key from the one on the test phone (' + exp + '). An APK signed with it '
                 'could not update the installed app. The secret was changed or mistyped. Nothing was built.')

if __name__ == '__main__':
    main()
