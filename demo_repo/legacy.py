# legacy.py — legacy data interchange (do not extend)
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import os


def encrypt_legacy(data: bytes, key: bytes):
    # Broken: DES / 3DES (TripleDES) offer inadequate effective key strength.
    cipher = Cipher(algorithms.TripleDES(key), modes.CBC(os.urandom(8)))  # ecdat: criticality=medium
    enc = cipher.encryptor()
    return enc.update(data) + enc.finalize()


def encrypt_des_single(data: bytes, key: bytes):
    cipher = Cipher(algorithms.DES(key), modes.ECB())  # 3DES/DES — ecdat: criticality=medium
    enc = cipher.encryptor()
    return enc.update(data) + enc.finalize()
