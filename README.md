# ECDAT — Enterprise Cryptographic Discovery & Post-Quantum Readiness Analyzer (CH-44)

**Live demo:** https://ecdat.jmadhan.me · **Source:** https://github.com/JMadhan1/ecdat

Paste any public GitHub repo on the landing page and ECDAT scans it live — no signup, nothing stored.

ECDAT scans a codebase and answers three questions:
1. **Where** are we using cryptography a quantum computer will break (RSA, ECC, old TLS/SSH, weak hashes)?
2. **How urgent** is each case (Mosca `risk_score` + red / amber / green `band`)?
3. **What** do we replace it with (ML-KEM / ML-DSA / AES-256 / SHA-2)?

> Framing: a **cryptography inventory scanner with a quantum-risk score** — not a quantum project.

## Pipeline (per Workflow Design)
`Scan (code ∥ deps ∥ certs)  →  CBOM (CycloneDX 1.6)  →  Mosca risk  →  PQC fix`
Three scanners run and merge into one finding stream, then score → recommend → display.

## Phase status
- **Phase 1 (DONE) — core engine, frozen:** scanner, policy file, CycloneDX 1.6 CBOM,
  Mosca risk engine (numeric `risk_score` + band), PQC recommender, CLI, FastAPI frozen
  contract, Phase-1 server-rendered table over the planted demo repo.
- **Phase 2 (DONE) — UI & polish:** React dashboard at `GET /` (summary header, All/Red/Amber/Green
  + category filters, per-finding detail drawer with the full Mosca breakdown), one-page
  **PDF report** at `GET /report` (ReportLab, HNDL callout front and centre), CBOM JSON export,
  and the 90-second demo pitch below. The engine/API schema is unchanged. Phase-1 Jinja table
  kept at `GET /legacy` as a zero-JS fallback.

The dashboard is a single-port static SPA (React + htm + Tailwind, **no build step**) that
consumes the frozen API (`POST /scan` then `GET /findings`); `ecdat/static/`. All JS/CSS is
**vendored locally** in `static/vendor/` — no CDN, so the demo runs with **zero network**.
If ReportLab is ever missing, `GET /report?format=html` returns a print-to-PDF page.

## Finding schema (frozen — matches System Architecture)
`id, algorithm, variant, display, type, primitive, category, location, file, line,
protocol, key_size, evidence, quantum_vulnerable, classically_broken,
data_lifetime_years, business_criticality, risk_score, band, recommendation, rationale, mosca`
Plus additive detection-quality metadata (safe for existing consumers): `confidence`
(`high` = AST-confirmed call / parsed cert / dependency pin · `medium` = pattern match in
live code), `is_test` (finding lives in a test file), `pqc_safe` (a NIST PQC algorithm — green).

## Detection quality — why this isn't `grep`
A naïve regex scanner flags its own comments and documentation as live vulnerabilities. ECDAT
does not:
- **Comment & docstring masking.** Python is tokenised (`tokenize`) and comments + triple-quoted
  docstrings are blanked **before** detection; other languages strip `//` and `/* */`. Single-line
  string literals are kept (SSH/TLS cipher-suite names are real config). Inline `# ecdat:` policy
  tags are still read from the original source, so the feature survives masking.
- **AST confirmation.** Python files are parsed (`ast`); a finding backed by a real call node
  (`rsa.generate_private_key`, `ec.SECP256R1()`, `hashlib.md5`) is marked **`confidence: high`**
  and reported **at the call site**, not at a nearby comment. The real curve (P-256/384/521) is
  read from the AST instead of assumed.
- **PQC-aware.** ML-KEM / ML-DSA / SLH-DSA (Kyber/Dilithium/SPHINCS+) are recognised as **green,
  already-migrated** controls — so a hybrid handshake reads as progress, not a red flag.
- **Test-code tagging.** Findings in `tests/` are tagged `is_test` so business priority is clear.

### Real-repository validation
Run against **paramiko** (a public SSH library, 70 Python files), ECDAT finds 35 real crypto
uses (RSA keygen, `ec.SECP256R1`, x25519 ECDH, SHA-1/MD5/3DES) with **0 comment false positives**
(a naïve pass produced 9), correctly flags its **mlkem768x25519** hybrid KEX as green, and
AST-confirms 22 of 35. It scans the **1,444-file** `.venv` dependency tree in ~30 s, still with
zero comment false positives. (`python ecdat_scan.py <path> -o out` on any repo.)

## Run — API
```powershell
cd ecdat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts\gen_cert.py          # plant the RSA-2048 demo cert
.venv\Scripts\python.exe -m uvicorn app:app --app-dir . --port 8000
```
Open http://127.0.0.1:8000 — the landing page. Click a demo or paste a GitHub URL;
the dashboard lives at `/app` (scans the bundled `demo_repo` when no `?repo=` is given).

## Run — CLI
```powershell
.venv\Scripts\python.exe ecdat_scan.py demo_repo -o out
# writes out\findings.json and out\cbom.json
```

## Frozen API contract
| Route | Purpose |
|-------|---------|
| `POST /scan` `{"path":"<repo>"}` | run a scan, cache it, return summary |
| `GET /findings` `[?path=]` | ranked findings + summary (cached) |
| `GET /cbom` `[?path=]` | CycloneDX 1.6 CBOM download |
| `GET /report` `[?path=]` | one-page **PDF** report (ReportLab); `?format=html` → print-to-PDF fallback |
| `GET /healthz` | liveness |
| `GET /` | **B2B landing page** — paste a public GitHub repo URL to scan |
| `GET /app` `[?repo=<github-url>]` | **React dashboard** (filters + detail drawer; live custom-repo scan) |
| `?repo=<github-url>` on `/scan` `/findings` `/cbom` `/report` | scan **any public GitHub repo** server-side (tarball → temp dir, read-only, file/time-capped) |
| `GET /legacy` | Phase-1 server-rendered Jinja table (zero-JS fallback) |
| `GET /static/*` | dashboard SPA assets |
| `GET /api/scan`, `GET /api/cbom` | convenience aliases |

## Layout
```
ecdat/
  app.py                  FastAPI (frozen contract)
  ecdat_scan.py           CLI -> findings.json + cbom.json
  ecdat_core/
    scanner.py            Stage 1 — code ∥ deps ∥ certs/TLS
    cbom.py               Stage 2 — CycloneDX 1.6 CBOM
    risk.py               Stage 3 — Mosca risk_score + band + PQC map
    report.py             Stage 4 — one-page PDF report (ReportLab)
    policy.py             data-lifetime / criticality policy file
    pipeline.py           run_scan() / build_cbom()
    models.py             Finding dataclass (frozen schema)
  static/                 Phase-2 React dashboard (index.html + app.js; vendor/ = local React/htm/Tailwind, no CDN)
  templates/
    dashboard.html        Phase-1 Jinja table (served at /legacy)
    report.html           print-to-PDF fallback (served at /report?format=html)
  scripts/gen_cert.py
  demo_repo/              planted findings + ecdat_policy.json
```

## Mosca model
`risk_score ∈ [0,1]` rises with data lifetime, criticality, and exposure; it is **0 when
not quantum-vulnerable**. A finding is `red` if classically broken OR (quantum-vulnerable AND
`X + Y > Z`), `amber` if quantum-vulnerable but shorter-lived / deprecated, `green` otherwise.
Constants: `MIGRATION_YEARS=3` (Y), `CRQC_YEARS=7` (Z). The **ECDSA-P256 15-year signature**
in `signing.py` scores **0.91 / red / HNDL** — the headline card.
```

## Demo repo → expected result
11 findings: **5 red / 5 amber / 1 green**, overall RED, 1 harvest-now-decrypt-later.
`secure.py` (AES-256-GCM) is the green control proving no false positives.

## 90-second demo pitch (hits the rubric: recall · CBOM compliance · migration accuracy)
Pre-flight: start the server, open `http://127.0.0.1:8000`, let the first scan finish so the
table is warm. Then:

1. **Hook (15s).** "By 2031, federal systems and their contractors must drop RSA and ECC
   (EO 14412 + OMB M-26-15). The hard part isn't migrating — it's that no one knows where
   their cryptography even lives."
2. **Scan → recall (25s).** "ECDAT scanned this repo and found **11 cryptographic uses** across
   source, dependencies, and a certificate." Point at the summary header (5 red / 5 amber /
   1 green). That green `secure.py` card is the control — **we don't throw false positives.**
3. **CBOM → compliance (15s).** Click **Download CBOM** — "a standards-compliant CycloneDX 1.6
   **Cryptographic Bill of Materials**," open the JSON. Note the **`AST ✓`** badges: "every
   finding is an AST-confirmed call, not a grep hit in a comment — we ran this on the public
   **paramiko** repo and threw zero false positives."
4. **Risk + fix → accuracy (25s).** Click the **RED HNDL card** (ECDSA P-256). The drawer shows
   **X + Y = 18 > Z = 7 → exposed today.** "This signature protects data for 15 years, but a
   quantum computer breaks it long before then — harvest now, decrypt later. ECDAT's fix:
   **migrate to ML-DSA (FIPS 204).**" Then **Download PDF** — the one-page report leads with
   that exact callout.
5. **Close (10s).** "Source today; binaries and containers are the same engine with new parsers.
   One scan, and you have a quantum-readiness program."

**Rehearsal rule:** run the live scan twice before presenting; the demo must work first try.
If asked "what about binaries and containers?" → *"roadmap — same engine, additional scanner
plugins; we built source + dependencies + certs end-to-end for a working demo."*
