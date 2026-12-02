"""15·16번이 함께 쓰는 실습용 로컬 CA. 만든 키는 메모리와 임시 폴더에만 둔다."""
import datetime as dt

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

NOW = dt.datetime(2026, 12, 3, tzinfo=dt.timezone.utc)


def name(cn: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])


def cert(subject: str, key, issuer: str, issuer_key, *, ca: bool, sans=(), days: int = 90) -> x509.Certificate:
    b = (x509.CertificateBuilder().subject_name(name(subject)).issuer_name(name(issuer))
         .public_key(key.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(NOW - dt.timedelta(days=1)).not_valid_after(NOW + dt.timedelta(days=days))
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
         .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
         .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer_key.public_key()), critical=False))
    if ca:
        b = b.add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
    else:
        b = (b.add_extension(x509.SubjectAlternativeName([x509.DNSName(s) for s in sans]), critical=False)
             .add_extension(x509.KeyUsage(True, False, False, False, False, False, False, False, False), critical=True)
             .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False))
    return b.sign(issuer_key, hashes.SHA256())


def make_chain(sans=("api.local.test",)):
    root_k, mid_k, leaf_k = (ec.generate_private_key(ec.SECP256R1()) for _ in range(3))
    root = cert("Demo Root CA", root_k, "Demo Root CA", root_k, ca=True, days=3650)
    mid = cert("Demo Intermediate", mid_k, "Demo Root CA", root_k, ca=True, days=1825)
    leaf = cert(sans[0], leaf_k, "Demo Intermediate", mid_k, ca=False, sans=sans)
    return root, mid, leaf, leaf_k, (root_k, mid_k)
