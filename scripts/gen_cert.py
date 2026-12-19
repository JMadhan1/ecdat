"""Generate the planted RSA-2048 demo certificate (amber finding).

Run once:  python scripts/gen_cert.py
Writes demo_repo/certs/server.crt
"""
import datetime
import os

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(os.path.dirname(HERE), "demo_repo", "certs")
OUT = os.path.join(OUT_DIR, "server.crt")


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "demo.ecdat.local"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "ECDAT Demo Corp"),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + datetime.timedelta(days=365))
        .sign(key, hashes.SHA256())
    )
    with open(OUT, "wb") as fh:
        fh.write(cert.public_bytes(serialization.Encoding.PEM))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
