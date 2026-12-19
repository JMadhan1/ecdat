"""Compliance & timeline mapping + an A-F post-quantum readiness grade.

Maps each finding to its regulatory status and the deadline by which it must be
gone, then rolls the whole scan up into a single auditor-facing readiness grade.

Timelines (see NIST IR 8547, NSA CNSA 2.0, NIST SP 800-131A, RFC 8996):
  * Classically broken (MD5, SHA-1, 3DES, RC4, RSA<2048)  -> DISALLOWED today.
  * Quantum-vulnerable public-key (RSA, ECDSA, ECDH, DH)  -> deprecated after
    2030, disallowed after 2035; CNSA 2.0 requires PQC for NSS by 2031.
  * TLS 1.0 / 1.1                                          -> deprecated (RFC 8996).
  * NIST PQC (ML-KEM / ML-DSA / SLH-DSA)                   -> COMPLIANT.
"""
from __future__ import annotations


def _get(f, k, default=None):
    return f.get(k, default) if isinstance(f, dict) else getattr(f, k, default)


def status(f) -> dict:
    """Return {status, deadline, framework, note} for a single finding."""
    if _get(f, "pqc_safe"):
        return {"status": "compliant", "deadline": "—", "framework": "FIPS 203/204",
                "note": "NIST post-quantum standard — compliant, keep it."}
    if _get(f, "classically_broken"):
        return {"status": "disallowed", "deadline": "now", "framework": "NIST SP 800-131A",
                "note": "Already disallowed by NIST — remediate immediately."}
    if _get(f, "quantum_vulnerable"):
        exposed = (_get(f, "mosca") or {}).get("exposed")
        note = ("Harvest-now-decrypt-later exposure — migrate now. " if exposed else "")
        return {"status": "deprecated", "deadline": "2030", "framework": "NIST IR 8547 · CNSA 2.0",
                "note": note + "Deprecated after 2030, disallowed after 2035; CNSA 2.0 PQC by 2031."}
    if _get(f, "primitive") == "protocol":
        return {"status": "deprecated", "deadline": "now", "framework": "RFC 8996",
                "note": "TLS 1.0 / 1.1 formally deprecated — disable."}
    if _get(f, "weak_symmetric"):
        return {"status": "acceptable", "deadline": "2030", "framework": "CNSA 2.0",
                "note": "Acceptable today; move to AES-256 for quantum margin."}
    if _get(f, "deprecated"):
        return {"status": "deprecated", "deadline": "—", "framework": "Supply-chain",
                "note": "Unmaintained crypto dependency — replace."}
    if _get(f, "strong"):
        return {"status": "compliant", "deadline": "—", "framework": "CNSA 2.0",
                "note": "Quantum-safe symmetric — compliant."}
    return {"status": "review", "deadline": "—", "framework": "—", "note": "Flagged for manual review."}


_GRADE_BANDS = [(90, "A"), (80, "B"), (70, "C"), (55, "D"), (0, "F")]
_GRADE_LABEL = {
    "A": "Post-quantum ready", "B": "Largely ready", "C": "Migration needed",
    "D": "At risk", "F": "Critically exposed",
}


def readiness_grade(findings) -> dict:
    """Roll findings into a 0-100 readiness score and an A-F grade."""
    red = sum(1 for f in findings if _get(f, "band") == "red")
    amber = sum(1 for f in findings if _get(f, "band") == "amber")
    exposed = sum(1 for f in findings if (_get(f, "mosca") or {}).get("exposed"))
    disallowed = sum(1 for f in findings if _get(f, "classically_broken"))
    score = 100 - 7 * red - 2 * amber - 3 * exposed - 2 * disallowed
    score = max(0, min(100, score))
    grade = next(g for thr, g in _GRADE_BANDS if score >= thr)
    return {
        "grade": grade,
        "grade_score": score,
        "grade_label": _GRADE_LABEL[grade],
        "disallowed": disallowed,
    }
