# signing.py — long-lived document signing service
# THE MONEY SHOT: long data shelf-life + quantum-breakable algorithm.
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes


def sign_legal_document(private_key, document: bytes):
    # These signed documents must remain valid and verifiable for 15 years.
    # ECDSA P-256 is quantum-breakable long before that window closes.
    # ecdat: data_lifetime=15 criticality=high
    signature = private_key.sign(document, ec.ECDSA(hashes.SHA256()))
    return signature


def new_signing_key():
    # ECDSA on the NIST P-256 (secp256r1) curve.
    return ec.generate_private_key(ec.SECP256R1())  # ecdat: data_lifetime=15 criticality=high
