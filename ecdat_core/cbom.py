"""Stage 2 - CBOM generator (CycloneDX 1.6 Cryptographic Bill of Materials).

Algorithm/protocol findings become `cryptographic-asset` components; dependency
findings become `library` components. ECDAT risk metadata rides along as
`properties`, so the document stays a valid, standard CBOM while carrying the
quantum-risk score.
"""
from __future__ import annotations

import datetime
import uuid
from typing import List

from .models import Finding

# ECDAT primitive -> CycloneDX cryptoProperties.algorithmProperties.primitive
_PRIMITIVE_MAP = {
    "pke": "pke",
    "keyagree": "key-agree",
    "signature": "signature",
    "hash": "hash",
    "blockcipher": "block-cipher",
    "streamcipher": "stream-cipher",
    "ae": "ae",
}


def _props(f: Finding) -> list:
    return [
        {"name": "ecdat:band", "value": f.band},
        {"name": "ecdat:riskScore", "value": str(f.risk_score)},
        {"name": "ecdat:quantumVulnerable", "value": str(f.quantum_vulnerable).lower()},
        {"name": "ecdat:classicallyBroken", "value": str(f.classically_broken).lower()},
        {"name": "ecdat:dataLifetimeYears", "value": str(f.data_lifetime_years)},
        {"name": "ecdat:businessCriticality", "value": f.business_criticality},
        {"name": "ecdat:moscaExposed", "value": str(f.mosca.get("exposed", False)).lower()},
        {"name": "ecdat:recommendation", "value": f.recommendation},
        {"name": "ecdat:confidence", "value": f.confidence},
        {"name": "ecdat:isTest", "value": str(f.is_test).lower()},
        {"name": "ecdat:pqcSafe", "value": str(f.pqc_safe).lower()},
    ]


def _crypto_component(f: Finding) -> dict:
    if f.primitive == "protocol":
        crypto_props = {
            "assetType": "protocol",
            "protocolProperties": {"type": "tls", "version": f.variant or (f.protocol or "")},
        }
    else:
        algo_props = {
            "primitive": _PRIMITIVE_MAP.get(f.primitive, "other"),
            "nistQuantumSecurityLevel": 0 if f.quantum_vulnerable else 1,
        }
        if f.variant:
            algo_props["parameterSetIdentifier"] = f.variant
        if f.key_size:
            algo_props["classicalSecurityLevel"] = f.key_size
        crypto_props = {"assetType": "algorithm", "algorithmProperties": algo_props}

    return {
        "type": "cryptographic-asset",
        "bom-ref": f.id,
        "name": f.display,
        "cryptoProperties": crypto_props,
        "evidence": {"occurrences": [{"location": f.location}]},
        "properties": _props(f),
    }


def _library_component(f: Finding) -> dict:
    return {
        "type": "library",
        "bom-ref": f.id,
        "name": f.algorithm,
        "evidence": {"occurrences": [{"location": f.location}]},
        "properties": _props(f) + [{"name": "ecdat:note", "value": f.headline}],
    }


def build_cbom(findings: List[Finding], target: str) -> dict:
    components = [
        _library_component(f) if f.primitive == "library" else _crypto_component(f)
        for f in findings
    ]
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "tools": {
                "components": [
                    {"type": "application", "name": "ECDAT", "version": "0.1.0",
                     "description": "Enterprise Cryptographic Discovery & Post-Quantum Readiness Analyzer"}
                ]
            },
            "component": {"type": "application", "name": target},
        },
        "components": components,
    }
