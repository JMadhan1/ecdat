"""Data model for a single cryptographic finding.

Schema matches `ECDAT System Architecture` (frozen): id, algorithm, variant,
type, location, protocol, data_lifetime_years, business_criticality,
quantum_vulnerable, risk_score, band, recommendation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

# primitive -> coarse `type` used by the frozen schema
PRIMITIVE_TYPE = {
    "pke": "asymmetric",
    "keyagree": "asymmetric",
    "signature": "asymmetric",
    "blockcipher": "symmetric",
    "streamcipher": "symmetric",
    "ae": "symmetric",
    "hash": "hash",
    "protocol": "protocol",
    "library": "library",
}


@dataclass
class Finding:
    # --- identity / location ---
    id: str                            # e.g. "f-012" style stable id
    algorithm: str                     # crypto primitive, e.g. "ECDSA", "RSA", "MD5"
    primitive: str                     # pke|keyagree|signature|hash|blockcipher|ae|protocol|library
    file: str
    line: int
    variant: str = ""                  # key size or curve, e.g. "P-256", "1024"
    type: str = ""                     # asymmetric|symmetric|hash|protocol|library (derived)
    category: str = "source"           # source|dependency|certificate|protocol
    evidence: str = ""
    protocol: Optional[str] = None
    key_size: Optional[int] = None

    # --- crypto facts ---
    quantum_vulnerable: bool = False
    classically_broken: bool = False
    deprecated: bool = False
    weak_symmetric: bool = False
    strong: bool = False
    pqc_safe: bool = False               # NIST PQC algorithm already in use (ML-KEM/ML-DSA/SLH-DSA)

    # --- detection quality (additive metadata; schema-compatible) ---
    confidence: str = "medium"           # high (AST-confirmed call / parsed cert / dep) | medium (regex in live code)
    is_test: bool = False                # finding lives in a test file (lower business priority)

    # --- Mosca inputs ---
    data_lifetime_years: int = 5
    business_criticality: str = "medium"

    # --- risk-engine outputs ---
    risk_score: float = 0.0            # Mosca score 0..1
    band: str = "green"                # red|amber|green
    headline: str = ""
    mosca: dict = field(default_factory=dict)
    recommendation: str = ""           # short PQC label, e.g. "ML-DSA (FIPS 204)"
    rationale: str = ""                # one-sentence drawer explanation

    def __post_init__(self):
        if not self.type:
            self.type = PRIMITIVE_TYPE.get(self.primitive, "other")

    # ---- derived views ----
    @property
    def location(self) -> str:
        return f"{self.file}:{self.line}"

    @property
    def display(self) -> str:
        return f"{self.algorithm} {self.variant}".strip() if self.variant else self.algorithm

    @property
    def severity(self) -> str:
        """Back-compat alias for `band`."""
        return self.band

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "algorithm": self.algorithm,
            "variant": self.variant,
            "display": self.display,
            "type": self.type,
            "primitive": self.primitive,
            "category": self.category,
            "location": self.location,
            "file": self.file,
            "line": self.line,
            "protocol": self.protocol,
            "key_size": self.key_size,
            "evidence": self.evidence,
            "quantum_vulnerable": self.quantum_vulnerable,
            "classically_broken": self.classically_broken,
            "data_lifetime_years": self.data_lifetime_years,
            "business_criticality": self.business_criticality,
            "risk_score": self.risk_score,
            "band": self.band,
            "severity": self.band,
            "headline": self.headline,
            "recommendation": self.recommendation,
            "rationale": self.rationale,
            "mosca": self.mosca,
            "confidence": self.confidence,
            "is_test": self.is_test,
            "pqc_safe": self.pqc_safe,
        }
