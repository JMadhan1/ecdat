"""SARIF 2.1.0 export — drop ECDAT findings straight into GitHub code scanning
(the Security tab) or gate any CI pipeline on them.

GitHub code scanning supports SARIF 2.1.0; `security-severity` drives its
severity, and `partialFingerprints` dedupes alerts across runs.
"""
from __future__ import annotations

_LEVEL = {"red": "error", "amber": "warning", "green": "note"}
_SEVERITY = {"red": "8.0", "amber": "5.0", "green": "0.0"}
_VERSION = "0.1.0"


def build_sarif(result: dict) -> dict:
    """Build a SARIF 2.1.0 document from a run_scan() result dict."""
    findings = result.get("findings", [])
    rules: dict = {}
    results = []

    for f in findings:
        band = f.get("band", "green")
        rid = ((f.get("primitive") or "crypto") + "-" + (f.get("algorithm") or "unknown")).replace(" ", "_")
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "name": (f.get("algorithm") or "Crypto").replace(" ", ""),
                "shortDescription": {"text": f"{f.get('algorithm')} — {f.get('type')} cryptography"},
                "fullDescription": {"text": f.get("rationale") or f.get("headline") or ""},
                "helpUri": "https://ecdat.jmadhan.me",
                "defaultConfiguration": {"level": _LEVEL.get(band, "note")},
                "properties": {
                    "tags": ["cryptography", "post-quantum", "quantum-risk"],
                    "security-severity": _SEVERITY.get(band, "0.0"),
                },
            }
        msg = (f"{f.get('display')} at {f.get('location')} — {f.get('headline')} "
               f"Recommended migration: {f.get('recommendation')}.")
        results.append({
            "ruleId": rid,
            "level": _LEVEL.get(band, "note"),
            "message": {"text": msg},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": f.get("file")},
                    "region": {"startLine": max(1, int(f.get("line") or 1))},
                },
            }],
            "properties": {
                "band": band,
                "risk_score": f.get("risk_score"),
                "recommendation": f.get("recommendation"),
                "quantum_vulnerable": f.get("quantum_vulnerable"),
                "harvest_now_decrypt_later": (f.get("mosca") or {}).get("exposed", False),
                "compliance": (f.get("compliance") or {}).get("status"),
            },
            "partialFingerprints": {"ecdat/v1": f.get("id", "")},
        })

    summary = result.get("summary", {})
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {
                "name": "ECDAT",
                "fullName": "Enterprise Cryptographic Discovery & Post-Quantum Readiness Analyzer",
                "informationUri": "https://ecdat.jmadhan.me",
                "version": _VERSION,
                "rules": list(rules.values()),
            }},
            "results": results,
            "properties": {
                "target": result.get("target"),
                "readiness_grade": summary.get("grade"),
                "quantum_exposed": summary.get("quantum_exposed"),
            },
        }],
    }
