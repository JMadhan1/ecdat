"""End-to-end pipeline: scan -> policy -> score -> rank -> summarise, plus CBOM."""
from __future__ import annotations

import datetime
import os

from . import cbom as cbom_mod
from . import compliance as comp_mod
from . import risk as risk_mod
from . import sarif as sarif_mod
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

    # Per-finding compliance / timeline mapping, and an overall A-F readiness grade.
    findings_d = []
    for f in findings:
        d = f.to_dict()
        d["compliance"] = comp_mod.status(f)
        findings_d.append(d)
    grade = comp_mod.readiness_grade(findings)

    languages = sorted({_lang(f.file) for f in findings if f.category in ("source", "protocol")} - {""})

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
            "grade": grade["grade"],
            "grade_score": grade["grade_score"],
            "grade_label": grade["grade_label"],
            "disallowed": grade["disallowed"],
            "languages": languages,
        },
        "scan": {
            "source_files_scanned": stats.get("source_files_scanned", 0),
            "capped": stats.get("capped", False),
        },
        "findings": findings_d,
    }


_LANG_BY_EXT = {
    ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".go": "Go", ".java": "Java", ".rb": "Ruby", ".php": "PHP",
    ".c": "C", ".cpp": "C++", ".cs": "C#",
}


def _lang(rel_path: str) -> str:
    return _LANG_BY_EXT.get(os.path.splitext(rel_path or "")[1].lower(), "")


def build_cbom(path: str, limits: dict | None = None, target_label: str | None = None) -> dict:
    """Scan a repo and return a CycloneDX 1.6 CBOM document."""
    path, findings = _scored(path, limits=limits)
    return cbom_mod.build_cbom(findings, target_label or os.path.basename(path.rstrip("/\\")) or path)


def build_sarif(path: str, limits: dict | None = None, target_label: str | None = None) -> dict:
    """Scan a repo and return a SARIF 2.1.0 document (GitHub code scanning / CI)."""
    result = run_scan(path, limits=limits, target_label=target_label)
    return sarif_mod.build_sarif(result)
