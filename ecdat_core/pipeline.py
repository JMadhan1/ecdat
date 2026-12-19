"""End-to-end pipeline: scan -> policy -> score -> rank -> summarise, plus CBOM."""
from __future__ import annotations

import datetime
import os

from . import cbom as cbom_mod
from . import risk as risk_mod
from .policy import apply_policy, load_policy
from .scanner import scan_repo


def _scored(path: str):
    """Scan, apply policy, score, rank. Returns (abs_path, findings)."""
    path = os.path.abspath(path)
    findings = scan_repo(path)
    apply_policy(findings, load_policy(path))
    for f in findings:
        risk_mod.assess(f)
    return path, risk_mod.rank(findings)


def run_scan(path: str) -> dict:
    """Scan a repo and return a ranked, scored result dict."""
    path, findings = _scored(path)

    counts = {"red": 0, "amber": 0, "green": 0}
    for f in findings:
        counts[f.band] = counts.get(f.band, 0) + 1
    overall = "red" if counts["red"] else ("amber" if counts["amber"] else "green")
    quantum_exposed = sum(1 for f in findings if f.mosca.get("exposed"))

    return {
        "target": os.path.basename(path.rstrip("/\\")) or path,
        "target_path": path,
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "summary": {
            "total": len(findings),
            "red": counts["red"],
            "amber": counts["amber"],
            "green": counts["green"],
            "overall": overall,
            "quantum_exposed": quantum_exposed,
        },
        "findings": [f.to_dict() for f in findings],
    }


def build_cbom(path: str) -> dict:
    """Scan a repo and return a CycloneDX 1.6 CBOM document."""
    path, findings = _scored(path)
    return cbom_mod.build_cbom(findings, os.path.basename(path.rstrip("/\\")) or path)
