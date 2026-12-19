# tls_config.py — transport security configuration
import ssl


def build_legacy_context():
    # Deprecated: TLS 1.0 / TLS 1.1 are disallowed by modern baselines.
    context = ssl.SSLContext(ssl.PROTOCOL_TLSv1)   # ecdat: criticality=medium
    context.minimum_version = ssl.TLSVersion.TLSv1
    context.maximum_version = ssl.TLSVersion.TLSv1_1
    return context


LEGACY_CIPHERS = "TLS 1.0, TLS 1.1 enabled for legacy clients"
