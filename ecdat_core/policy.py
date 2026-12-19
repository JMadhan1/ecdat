"""Optional policy file for data lifetime & business criticality.

The code can't tell you how long a secret must stay secret, so ECDAT reads an
optional `ecdat_policy.json` at the repo root (per the System Architecture doc).
Precedence: policy-file rule  >  inline `ecdat:` code tag  >  built-in default.

Format:
{
  "defaults": {"data_lifetime_years": 5, "business_criticality": "medium"},
  "rules": [
    {"match": "signing.py", "data_lifetime_years": 15, "business_criticality": "high"}
  ]
}
`match` is a case-insensitive substring tested against each finding's location.
"""
from __future__ import annotations

import json
import os
from typing import Optional

from .models import Finding

POLICY_FILE = "ecdat_policy.json"


def load_policy(repo: str) -> Optional[dict]:
    path = os.path.join(repo, POLICY_FILE)
    if not os.path.isfile(path):
        return None
    try:
        return json.load(open(path, "r", encoding="utf-8"))
    except Exception:
        return None


def apply_policy(findings: list[Finding], policy: Optional[dict]) -> list[Finding]:
    if not policy:
        return findings
    rules = policy.get("rules", [])
    for f in findings:
        loc = f.location.lower()
        for rule in rules:
            m = str(rule.get("match", "")).lower()
            if m and m in loc:
                if "data_lifetime_years" in rule:
                    f.data_lifetime_years = int(rule["data_lifetime_years"])
                if "business_criticality" in rule:
                    f.business_criticality = str(rule["business_criticality"])
                break
    return findings
