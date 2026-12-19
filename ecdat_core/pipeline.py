"""End-to-end pipeline: scan -> policy -> score -> rank -> summarise, plus CBOM."""
from __future__ import annotations

import datetime
import os

from . import cbom as cbom_mod
from . import risk as risk_mod
from .policy import apply_policy, load_policy
from .scanner import scan_repo


def _scored(path: str, limits: dict | None = None, stats: dict | None = None):
    """Scan, apply policy, score, rank. Returns (abs_path, findings)."""
    path = os.path.abspath(path)
    findings = scan_repo(path, limits=limits, stats=stats)
    apply_policy(findings, load_policy(path))
    for f in findings:
        risk_mod.assess(f)
    return path, risk_mod.rank(findings)


def run_scan(path: str, limits: dict | None = None, target_label: str | None = None) -> dict:
    """Scan a repo and return a ranked, scored result dict."""
    stats: dict = {}
    path, findings = _scored(path, limits=limits, stats=stats)

    counts = {"red": 0, "amber": 0, "green": 0}
    for f in findings:
        counts[f.band] = counts.get(f.band, 0) + 1
    overall = "red" if counts["red"] else ("amber" if counts["amber"] else "green")
    quantum_exposed = sum(1 for f in findings if f.mosca.get("exposed"))

    return {
        "target": target_label or os.path.basename(path.rstrip("/\\")) or path,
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
        "scan": {
            "source_files_scanned": stats.get("source_files_scanned", 0),
            "capped": stats.get("capped", False),
        },
        "findings": [f.to_dict() for f in findings],
    }


def build_cbom(path: str, limits: dict | None = None, target_label: str | None = None) -> dict:
    """Scan a repo and return a CycloneDX 1.6 CBOM document."""
    path, findings = _scored(path, limits=limits)
    return cbom_mod.build_cbom(findings, target_label or os.path.basename(path.rstrip("/\\")) or path)
