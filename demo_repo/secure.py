# secure.py — modern, correct cryptography (should scan GREEN)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os


def encrypt_modern(data: bytes) -> bytes:
    # Good: AES-256-GCM is an authenticated cipher with a quantum-safe margin.
    key = AESGCM.generate_key(bit_length=256)  # AES-256-GCM — ecdat: criticality=high
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    return nonce + aesgcm.encrypt(nonce, data, None)
