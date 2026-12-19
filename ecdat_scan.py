"""ECDAT command-line scanner.

Usage:
    python ecdat_scan.py <repo> [-o OUTDIR]

Walks the repo and writes two files to OUTDIR (default: current directory):
    findings.json   ranked, scored findings + summary
    cbom.json       CycloneDX 1.6 Cryptographic Bill of Materials
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from ecdat_core import run_scan
from ecdat_core.pipeline import build_cbom


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ecdat_scan", description="ECDAT cryptographic inventory scanner")
    parser.add_argument("repo", help="path to the repository to scan")
    parser.add_argument("-o", "--outdir", default=".", help="output directory (default: .)")
    args = parser.parse_args(argv)

    repo = os.path.abspath(args.repo)
    if not os.path.isdir(repo):
        print(f"error: not a directory: {repo}", file=sys.stderr)
        return 2

    os.makedirs(args.outdir, exist_ok=True)
    result = run_scan(repo)
    cbom = build_cbom(repo)

    findings_path = os.path.join(args.outdir, "findings.json")
    cbom_path = os.path.join(args.outdir, "cbom.json")
    json.dump(result, open(findings_path, "w", encoding="utf-8"), indent=2)
    json.dump(cbom, open(cbom_path, "w", encoding="utf-8"), indent=2)

    s = result["summary"]
    print(f"ECDAT scanned {result['target']}")
    print(f"  findings: {s['total']}  (red {s['red']} / amber {s['amber']} / green {s['green']})")
    print(f"  overall risk: {s['overall'].upper()}   harvest-now-decrypt-later: {s['quantum_exposed']}")
    print(f"  wrote {findings_path}")
    print(f"  wrote {cbom_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
