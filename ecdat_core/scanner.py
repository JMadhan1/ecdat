"""Stage 1 - Scanner.

Three detectors sweep a repository in one pass and merge into a single finding
stream (per `ECDAT Workflow Design`):
  * code scanner          source files (Python via regex+ast assist, others regex)
  * dependency parser     requirements.txt / package.json / go.mod
  * cert / TLS reader     X.509 certificates + TLS/SSH config strings

Detection is a curated pattern list. Recall is tuned to patterns we can defend.
Scoring happens later (risk.py); this stage only answers "where is the crypto?".
"""
from __future__ import annotations

import ast
import io
import os
import re
import time
import tokenize
from typing import Iterable, Optional

from .models import Finding

# ----------------------------------------------------------------------------
# File walking
# ----------------------------------------------------------------------------
SOURCE_EXTS = {".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".java", ".rb", ".php", ".c", ".cpp", ".cs"}
CERT_EXTS = {".crt", ".pem", ".cer", ".der"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".idea", ".vscode"}


def walk_files(root: str) -> Iterable[str]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            yield os.path.join(dirpath, name)


# ----------------------------------------------------------------------------
# Source-code detectors (per-line regex)
# ----------------------------------------------------------------------------
DETECTORS = [
    {
        "key": "rsa", "algorithm": "RSA", "primitive": "pke", "type": "asymmetric",
        # Python / JS / Java / Go / C(OpenSSL)
        "regex": re.compile(r"(rsa\.generate_private_key|RSA\.generate|generateKeyPairSync\(['\"]rsa|KeyPairGenerator\.getInstance\(['\"]RSA|rsa\.GenerateKey|RSA_generate_key|EVP_RSA_gen|crypto/rsa)", re.I),
        "quantum_vulnerable": True,
    },
    {
        "key": "ecdsa", "algorithm": "ECDSA", "primitive": "signature", "type": "asymmetric",
        "variant": "P-256",
        # Python / Go (ecdsa.GenerateKey, elliptic.P256) / Java ("EC") / C (EC_KEY)
        "regex": re.compile(r"(\bECDSA\b|SECP256R1|secp256r1|prime256v1|ec\.generate_private_key|ecdsa\.GenerateKey|elliptic\.P(224|256|384|521)|KeyPairGenerator\.getInstance\(['\"]EC['\"]|EC_KEY_new|crypto/ecdsa)", re.I),
        "quantum_vulnerable": True,
    },
    {
        "key": "ecdh", "algorithm": "ECDH", "primitive": "keyagree", "type": "asymmetric",
        "regex": re.compile(r"(\bECDH\b|X25519|x25519|ec\.ECDH|ECDH_compute_key|crypto/ecdh)", re.I),
        "quantum_vulnerable": True,
    },
    {
        "key": "dh", "algorithm": "Diffie-Hellman", "primitive": "keyagree", "type": "asymmetric",
        "regex": re.compile(r"(DiffieHellman|dh\.generate_parameters|DHParameter|DH_generate|DH_new|KeyAgreement\.getInstance\(['\"]DH)", re.I),
        "quantum_vulnerable": True,
    },
    {
        "key": "md5", "algorithm": "MD5", "primitive": "hash", "type": "hash",
        "regex": re.compile(r"\b(hashlib\.md5|MD5|createHash\(['\"]md5|MessageDigest\.getInstance\(['\"]MD5)", re.I),
        "classically_broken": True,
    },
    {
        "key": "sha1", "algorithm": "SHA-1", "primitive": "hash", "type": "hash",
        "regex": re.compile(r"\b(hashlib\.sha1|SHA-?1|createHash\(['\"]sha1)", re.I),
        "classically_broken": True,
    },
    {
        "key": "des", "algorithm": "3DES / DES", "primitive": "blockcipher", "type": "symmetric",
        # TripleDES/DESede (py/java), 3DES, des.NewCipher (Go), DES_set_key (C)
        "regex": re.compile(r"(TripleDES|DES3|DESede|3DES|algorithms\.DES|\bDES\b|des\.New(Triple)?(DES)?Cipher|DES_set_key|DES_ecb|crypto/des)"),
        "classically_broken": True,
    },
    {
        "key": "rc4", "algorithm": "RC4", "primitive": "streamcipher", "type": "symmetric",
        "regex": re.compile(r"(\bARC4\b|\bRC4\b|rc4\.NewCipher|RC4_set_key|crypto/rc4)"),
        "classically_broken": True,
    },
    {
        "key": "tls_legacy", "algorithm": "TLS", "primitive": "protocol", "type": "protocol",
        "variant": "1.0 / 1.1",
        # Python / Go (VersionTLS10) / Java (getInstance "TLSv1") / C (TLSv1_method)
        "regex": re.compile(r"(PROTOCOL_TLSv1(_1)?\b|TLSVersion\.TLSv1\b|TLSv1\.1|TLS\s*1\.[01]|SSLv3|SSLv23|VersionTLS1[01]\b|getInstance\(['\"]TLSv1|TLSv1(_1)?_method|SSLv3_method)", re.I),
        "deprecated": True,
    },
    {
        "key": "aes128", "algorithm": "AES-128", "primitive": "blockcipher", "type": "symmetric",
        "regex": re.compile(r"(AES-?128|bit_length\s*=\s*128)", re.I),
        "weak_symmetric": True,
    },
    {
        "key": "aesgcm", "algorithm": "AES-256-GCM", "primitive": "ae", "type": "symmetric",
        "regex": re.compile(r"(AESGCM|AES-?256-?GCM|AES-?256)", re.I),
        "strong": True, "ast_names": {"AESGCM"},
    },
    # --- post-quantum (already-migrated) algorithms: recognised as GREEN, not flagged ---
    {
        "key": "mlkem", "algorithm": "ML-KEM", "primitive": "keyagree", "type": "asymmetric",
        "variant": "FIPS 203",
        "regex": re.compile(r"\b(ML-?KEM\w*|MLKEM\d*|Kyber\d*|CRYSTALS[-_]?Kyber)\b", re.I),
        "pqc_safe": True, "ast_names": {"MLKEM", "ML_KEM", "Kyber", "Kyber512", "Kyber768", "Kyber1024"},
    },
    {
        "key": "mldsa", "algorithm": "ML-DSA", "primitive": "signature", "type": "asymmetric",
        "variant": "FIPS 204",
        "regex": re.compile(r"\b(ML-?DSA\w*|MLDSA\d*|Dilithium\d*|CRYSTALS[-_]?Dilithium)\b", re.I),
        "pqc_safe": True, "ast_names": {"MLDSA", "ML_DSA", "Dilithium"},
    },
    {
        "key": "slhdsa", "algorithm": "SLH-DSA", "primitive": "signature", "type": "asymmetric",
        "variant": "FIPS 205",
        "regex": re.compile(r"\b(SLH-?DSA\w*|SPHINCS)\b", re.I),
        "pqc_safe": True, "ast_names": {"SLHDSA", "SLH_DSA", "SPHINCS"},
    },
]

# AST identifiers that confirm a REAL call for a given detector (-> high confidence).
_AST_NAMES = {
    "rsa": {"rsa.generate_private_key", "RSA.generate", "RSAPrivateKey", "RSAPublicKey"},
    "ecdsa": {"SECP256R1", "SECP384R1", "SECP521R1", "SECP256K1", "ec.generate_private_key",
              "EllipticCurvePrivateKey", "ECDSA"},
    "ecdh": {"X25519PrivateKey", "X25519PublicKey", "ECDH", "x25519"},
    "dh": {"DiffieHellman", "generate_parameters"},
    "md5": {"hashlib.md5", "md5"},
    "sha1": {"hashlib.sha1", "sha1"},
    "des": {"TripleDES", "DES3", "DESede"},
    "rc4": {"ARC4", "RC4"},
}
# ECDSA / EC curve class -> parameter set, so we report the real curve (not always P-256).
_CURVE_VARIANT = {"SECP256R1": "P-256", "SECP384R1": "P-384", "SECP521R1": "P-521", "SECP256K1": "secp256k1"}

_KEY_SIZE_RE = re.compile(r"key_size\s*=\s*(\d+)")
_BITLEN_RE = re.compile(r"bit_length\s*=\s*(\d+)")
_LIFETIME_RE = re.compile(r"data_lifetime\s*=\s*(\d+)")
_CRIT_RE = re.compile(r"criticality\s*=\s*(low|medium|high)", re.I)


def _rel(root: str, path: str) -> str:
    return os.path.relpath(path, root).replace("\\", "/")


def _file_tags(text: str) -> tuple[Optional[int], Optional[str]]:
    life = _LIFETIME_RE.search(text)
    crit = _CRIT_RE.search(text)
    return (int(life.group(1)) if life else None,
            crit.group(1).lower() if crit else None)


# ----------------------------------------------------------------------------
# Comment / docstring masking + AST confirmation  (precision: no grep-on-prose)
# ----------------------------------------------------------------------------
def _is_block_string(s: str) -> bool:
    body = s.lstrip("rRbBuUfF")
    return body[:3] in ('"""', "'''")


def _blank(grid: list[list[str]], start: tuple[int, int], end: tuple[int, int]) -> None:
    (sr, sc), (er, ec) = start, end
    sr -= 1; er -= 1
    for r in range(sr, er + 1):
        if r < 0 or r >= len(grid):
            continue
        row = grid[r]
        a = sc if r == sr else 0
        b = ec if r == er else len(row)
        for c in range(a, min(b, len(row))):
            row[c] = " "


def _clean_python(text: str) -> list[str]:
    """Blank out comments and triple-quoted strings (docstrings/prose); keep code
    and single-line string literals (cipher-suite names, config)."""
    grid = [list(ln) for ln in text.split("\n")]
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT or (tok.type == tokenize.STRING and _is_block_string(tok.string)):
                _blank(grid, tok.start, tok.end)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return _clean_generic(text)
    return ["".join(g) for g in grid]


def _clean_generic(text: str) -> list[str]:
    """Blank /* */ blocks and // line comments for non-Python source."""
    text = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
    return [re.sub(r"//.*$", "", ln) for ln in text.split("\n")]


def _clean_source(text: str, path: str) -> list[str]:
    return _clean_python(text) if path.lower().endswith(".py") else _clean_generic(text)


def _dotted(node: ast.AST) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr); node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


def _ast_idents(text: str) -> set[str]:
    """All identifiers / dotted call names in a Python file (empty if unparseable)."""
    names: set[str] = set()
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return names
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute):
            names.add(n.attr)
            d = _dotted(n)
            if d:
                names.add(d)
        elif isinstance(n, ast.Name):
            names.add(n.id)
    return names


def _looks_like_test(rel: str) -> bool:
    low = rel.lower()
    segs = low.split("/")
    base = segs[-1]
    return (base.startswith("test_") or base.endswith("_test.py") or base.endswith("_test.go")
            or base == "conftest.py" or "test" in segs[:-1] or "tests" in segs[:-1])


def scan_source_file(root: str, path: str) -> list[Finding]:
    try:
        text = open(path, "r", encoding="utf-8", errors="ignore").read()
    except OSError:
        return []
    orig_lines = text.splitlines()
    clean_lines = _clean_source(text, path)
    clean_text = "\n".join(clean_lines)
    rel = _rel(root, path)
    # `ecdat:` policy tags live in comments by design -> read them from the ORIGINAL
    # text; detection still runs on the comment-masked copy.
    file_life, file_crit = _file_tags(text)
    is_test = _looks_like_test(rel)
    idents = _ast_idents(text) if path.lower().endswith(".py") else set()

    findings: list[Finding] = []
    seen: set[str] = set()  # dedupe one finding per (detector, file)

    for det in DETECTORS:
        for i, line in enumerate(clean_lines, start=1):
            if not det["regex"].search(line):
                continue
            if det["key"] in seen:
                break
            seen.add(det["key"])

            variant = det.get("variant", "")
            key_size = None
            if det["key"] == "rsa":
                m = _KEY_SIZE_RE.search(clean_text)
                if m:
                    key_size = int(m.group(1))
                    variant = str(key_size)
            if det["key"] == "ecdsa":
                for curve, v in _CURVE_VARIANT.items():
                    if curve in idents:
                        variant = v
                        break
            if det["key"] == "aesgcm":
                m = _BITLEN_RE.search(clean_text)
                if m and m.group(1) == "128":
                    continue  # that's AES-128, handled by its own detector

            # AST confirmation -> high confidence (a real call, not a bare string)
            ast_names = det.get("ast_names", _AST_NAMES.get(det["key"], set()))
            confidence = "high" if (idents & ast_names) else "medium"

            orig_line = orig_lines[i - 1] if i - 1 < len(orig_lines) else ""
            evidence = orig_line.strip()[:200]
            line_life = _LIFETIME_RE.search(orig_line)
            line_crit = _CRIT_RE.search(orig_line)
            life = int(line_life.group(1)) if line_life else file_life
            crit = (line_crit.group(1).lower() if line_crit else file_crit)

            findings.append(Finding(
                id=f"src:{det['key']}:{rel}:{i}",
                algorithm=det["algorithm"],
                primitive=det["primitive"],
                type=det["type"],
                variant=variant,
                category="protocol" if det["primitive"] == "protocol" else "source",
                file=rel,
                line=i,
                evidence=evidence,
                key_size=key_size,
                protocol=f"TLS {variant}" if det["primitive"] == "protocol" else None,
                quantum_vulnerable=det.get("quantum_vulnerable", False),
                classically_broken=det.get("classically_broken", False),
                deprecated=det.get("deprecated", False),
                weak_symmetric=det.get("weak_symmetric", False),
                strong=det.get("strong", False),
                pqc_safe=det.get("pqc_safe", False),
                confidence=confidence,
                is_test=is_test,
                data_lifetime_years=life if life is not None else (2 if det["primitive"] == "protocol" else 5),
                business_criticality=crit or "medium",
            ))
            break
    return findings


# ----------------------------------------------------------------------------
# Dependency manifests
# ----------------------------------------------------------------------------
RISKY_PY_DEPS = {
    "pycrypto": "Unmaintained since 2013; known buffer-overflow CVEs.",
    "rsa": "Pure-Python RSA; slow and historically side-channel prone.",
    "pyopenssl": "Old OpenSSL bindings; prefer `cryptography`.",
    "m2crypto": "Legacy OpenSSL wrapper.",
}
RISKY_JS_DEPS = {
    "node-forge": "Ships its own crypto; audit versions carefully.",
    "crypto-js": "Pure-JS crypto with weak defaults in older versions.",
    "jsrsasign": "Large legacy crypto surface.",
}


def scan_requirements(root: str, path: str) -> list[Finding]:
    rel = _rel(root, path)
    findings = []
    for i, raw in enumerate(open(path, "r", encoding="utf-8", errors="ignore"), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        name = re.split(r"[<>=!~\s]", line, 1)[0].strip().lower()
        note = RISKY_PY_DEPS.get(name)
        if note:
            findings.append(Finding(
                id=f"dep:{name}:{rel}:{i}", algorithm=name, primitive="library", type="library",
                category="dependency", file=rel, line=i, evidence=line[:200],
                deprecated=True, data_lifetime_years=5, business_criticality="medium", headline=note,
                confidence="high",
            ))
    return findings


def scan_package_json(root: str, path: str) -> list[Finding]:
    rel = _rel(root, path)
    text = open(path, "r", encoding="utf-8", errors="ignore").read()
    findings = []
    for i, line in enumerate(text.splitlines(), start=1):
        for name, note in RISKY_JS_DEPS.items():
            if f'"{name}"' in line:
                findings.append(Finding(
                    id=f"dep:{name}:{rel}:{i}", algorithm=name, primitive="library", type="library",
                    category="dependency", file=rel, line=i, evidence=line.strip()[:200],
                    deprecated=True, headline=note,
                ))
    return findings


def scan_go_mod(root: str, path: str) -> list[Finding]:
    rel = _rel(root, path)
    findings = []
    for i, line in enumerate(open(path, "r", encoding="utf-8", errors="ignore"), start=1):
        if "golang.org/x/crypto" in line:
            findings.append(Finding(
                id=f"dep:x-crypto:{rel}:{i}", algorithm="golang.org/x/crypto", primitive="library",
                type="library", category="dependency", file=rel, line=i, evidence=line.strip()[:200],
                deprecated=True, headline="Pin to a current version; audit for deprecated ciphers.",
            ))
    return findings


# ----------------------------------------------------------------------------
# X.509 certificates
# ----------------------------------------------------------------------------
def scan_certificate(root: str, path: str) -> list[Finding]:
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives.asymmetric import rsa, ec, dsa
    except Exception:
        return []
    rel = _rel(root, path)
    try:
        data = open(path, "rb").read()
        try:
            cert = x509.load_pem_x509_certificate(data)
        except ValueError:
            cert = x509.load_der_x509_certificate(data)
    except Exception:
        return []

    pub = cert.public_key()
    algorithm, variant, primitive, quantum, key_size = "Unknown", "", "pke", False, None
    if isinstance(pub, rsa.RSAPublicKey):
        key_size = pub.key_size
        algorithm, variant, quantum = "RSA", str(key_size), True
    elif isinstance(pub, ec.EllipticCurvePublicKey):
        key_size = pub.curve.key_size
        algorithm, variant, primitive, quantum = "ECDSA", pub.curve.name, "signature", True
    elif isinstance(pub, dsa.DSAPublicKey):
        key_size = pub.key_size
        algorithm, variant, quantum = "DSA", str(key_size), True

    return [Finding(
        id=f"cert:{rel}", algorithm=algorithm, primitive=primitive, type="asymmetric",
        variant=variant, category="certificate", file=rel, line=1,
        evidence=f"subject={cert.subject.rfc4514_string()} sigalg={cert.signature_algorithm_oid._name}",
        key_size=key_size, quantum_vulnerable=quantum,
        data_lifetime_years=2, business_criticality="medium",
        headline="X.509 certificate public key.", confidence="high",
    )]


# ----------------------------------------------------------------------------
# Top-level repo scan (three detectors, merged stream)
# ----------------------------------------------------------------------------
def scan_repo(root: str, limits: dict | None = None, stats: dict | None = None) -> list[Finding]:
    """Scan a repo. `limits` may cap live/serverless scans:
      {"max_source_files": int, "time_budget_s": float}
    `stats` (if given) is filled with {"source_files_scanned", "capped"}.
    """
    root = os.path.abspath(root)
    limits = limits or {}
    max_files = limits.get("max_source_files")
    budget = limits.get("time_budget_s")
    t0 = time.time()
    findings: list[Finding] = []
    n_src = 0
    capped = False
    for path in walk_files(root):
        if budget and (time.time() - t0) > budget:
            capped = True
            break
        ext = os.path.splitext(path)[1].lower()
        base = os.path.basename(path).lower()
        if base == "requirements.txt":
            findings += scan_requirements(root, path)
        elif base == "package.json":
            findings += scan_package_json(root, path)
        elif base == "go.mod":
            findings += scan_go_mod(root, path)
        elif ext in CERT_EXTS:
            findings += scan_certificate(root, path)
        elif ext in SOURCE_EXTS:
            if max_files and n_src >= max_files:
                capped = True
                break
            n_src += 1
            findings += scan_source_file(root, path)
    if stats is not None:
        stats["source_files_scanned"] = n_src
        stats["capped"] = capped
    return findings
