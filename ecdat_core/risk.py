"""Stage 3 - Mosca risk engine + PQC recommendation.

Mosca's inequality:  X (data shelf-life) + Y (migration time) > Z (CRQC arrival)
  => the data is ALREADY exposed to "harvest now, decrypt later": migrate now.

Each quantum-vulnerable finding gets a 0..1 `risk_score` that rises with data
lifetime, business criticality, and Mosca exposure. Non-quantum-vulnerable
findings score 0 (they may still be `red` if classically broken).
"""
from __future__ import annotations

from .models import Finding

# Tunable horizons (years from "now").
CRQC_YEARS = 7          # Z: conservative CRQC arrival estimate (~2033)
MIGRATION_YEARS = 3     # Y: typical enterprise crypto-migration time

_CRIT_W = {"low": 0.3, "medium": 0.6, "high": 1.0}


def mosca_score(f: Finding) -> float:
    """0..1 quantum-risk score. Calibrated so ECDSA/15y/high ~= 0.91."""
    if not f.quantum_vulnerable:
        return 0.0
    x = f.data_lifetime_years
    lifetime_factor = min(x / 20.0, 1.0)
    crit_factor = _CRIT_W.get(f.business_criticality, 0.6)
    exposure_factor = min((x + MIGRATION_YEARS) / CRQC_YEARS, 1.0)
    score = 0.36 * lifetime_factor + 0.34 * crit_factor + 0.30 * exposure_factor
    return round(min(1.0, score), 2)


def _pqc_fix(f: Finding) -> tuple[str, str]:
    """Return (short recommendation, one-sentence rationale)."""
    p = f.primitive
    disp = f.display

    if p == "library":
        return ("Migrate to `cryptography` (pyca)",
                f"{disp} is unmaintained/deprecated; move to a supported library with modern defaults.")
    if p == "protocol":
        return ("TLS 1.3 + hybrid PQC",
                "TLS 1.0/1.1 are deprecated; TLS 1.3 adds a drop-in hybrid post-quantum handshake.")
    if p == "hash":
        return ("SHA-256 / SHA-3",
                f"{disp} is collision-broken; SHA-2/3 remain secure (a size bump, not a PQC swap).")
    if p in ("blockcipher", "streamcipher"):
        if f.weak_symmetric:
            return ("AES-256",
                    "AES-128 loses margin under Grover; AES-256 keeps a quantum-safe margin (size bump).")
        return ("AES-256-GCM",
                f"{disp} is broken; AES-256-GCM is the authenticated-encryption standard.")
    if p == "signature":
        if f.mosca.get("exposed"):
            return ("ML-DSA (FIPS 204)",
                    f"{disp} signing {f.data_lifetime_years}-year data is quantum-breakable well within "
                    f"that window - harvest now, decrypt later. Migrate to ML-DSA (FIPS 204).")
        return ("ML-DSA (FIPS 204)",
                f"{disp} signatures are broken by Shor's algorithm; ML-DSA is the NIST standard.")
    if p in ("pke", "keyagree"):
        return ("ML-KEM (FIPS 203)",
                f"{disp} key establishment is broken by Shor's algorithm; ML-KEM is the NIST standard.")
    if f.strong:
        return ("No action - quantum-safe", "AES-256 / SHA-2 retain adequate margin against known quantum attacks.")
    return ("Review for PQC replacement", "Flagged for manual review.")


def assess(f: Finding) -> Finding:
    """Classify a finding red/amber/green, attach risk_score + Mosca + PQC fix."""
    x = f.data_lifetime_years
    exposed = (x + MIGRATION_YEARS) > CRQC_YEARS

    # RSA under 2048 bits is also broken classically today.
    if f.algorithm == "RSA" and f.key_size and f.key_size < 2048:
        f.classically_broken = True

    f.mosca = {
        "data_shelf_life_years": x,
        "migration_time_years": MIGRATION_YEARS,
        "crqc_years": CRQC_YEARS,
        "x_plus_y": x + MIGRATION_YEARS,
        "exposed": bool(exposed and f.quantum_vulnerable),
    }
    f.risk_score = mosca_score(f)

    if f.pqc_safe:
        f.band = "green"
        f.headline = f.headline or f"{f.display} is a NIST post-quantum standard — already migrated."
        f.recommendation = "No action — already PQC-safe"
        f.rationale = (f"{f.display} is a NIST-standardized post-quantum algorithm; keep it. "
                       "Its presence is evidence of an in-progress migration.")
        return f

    if f.classically_broken:
        f.band = "red"
        f.headline = f.headline or f"{f.display} is broken by classical attacks today."
    elif f.quantum_vulnerable:
        if f.mosca["exposed"]:
            f.band = "red"
            f.headline = "Harvest-now, decrypt-later: data outlives the quantum threat."
        else:
            f.band = "amber"
            f.headline = f.headline or "Quantum-vulnerable; migrate before CRQC arrival."
    elif f.deprecated:
        f.band = "amber"
        f.headline = f.headline or "Deprecated / unmaintained."
    elif f.weak_symmetric:
        f.band = "amber"
        f.headline = f.headline or "Reduced quantum margin."
    elif f.strong:
        f.band = "green"
        f.headline = f.headline or "Quantum-safe margin."
    else:
        f.band = "green"
        f.headline = f.headline or "No quantum-relevant weakness detected."

    f.recommendation, f.rationale = _pqc_fix(f)
    return f


_ORDER = {"red": 0, "amber": 1, "green": 2}


def rank(findings: list[Finding]) -> list[Finding]:
    def keyf(f: Finding):
        crit = {"high": 0, "medium": 1, "low": 2}.get(f.business_criticality, 1)
        return (_ORDER.get(f.band, 3), -f.risk_score, crit, -(f.data_lifetime_years or 0))
    return sorted(findings, key=keyf)
