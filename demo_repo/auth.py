# auth.py — user authentication helpers
# NOTE: contains legacy cryptography flagged by ECDAT.
from cryptography.hazmat.primitives.asymmetric import rsa
import hashlib


def generate_user_keypair():
    # Weak: RSA-1024 is below the 2048-bit floor and factorable today.
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=1024,  # ecdat: data_lifetime=3 criticality=high
    )
    return private_key


def hash_password(password: str) -> str:
    # Broken: MD5 is collision-vulnerable and must not protect credentials.
    return hashlib.md5(password.encode()).hexdigest()  # ecdat: criticality=high


def legacy_token(password: str) -> str:
    # SHA-1 is deprecated for security use.
    return hashlib.sha1(password.encode()).hexdigest()
