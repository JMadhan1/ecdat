<div align="center">

# 🔐 ECDAT

### Enterprise Cryptographic Discovery & Post‑Quantum Readiness Analyzer

**Find the cryptography a quantum computer will break — in any repo, in seconds.**

[![Live Demo](https://img.shields.io/badge/▶_Live_Demo-ecdat.jmadhan.me-E11D48?style=for-the-badge)](https://ecdat.jmadhan.me)
[![Try a scan](https://img.shields.io/badge/Try_a_live_scan-/demo-0F172A?style=for-the-badge)](https://ecdat.jmadhan.me/demo)
[![Pitch Deck](https://img.shields.io/badge/📊_Pitch_Deck-download-6D28D9?style=for-the-badge)](https://ecdat.jmadhan.me/pitch)

![CycloneDX 1.6](https://img.shields.io/badge/CBOM-CycloneDX_1.6-6D28D9)
![SARIF 2.1.0](https://img.shields.io/badge/Export-SARIF_2.1.0-2563EB)
![NIST PQC](https://img.shields.io/badge/Fixes-ML--KEM_·_ML--DSA-059669)
![Mosca](https://img.shields.io/badge/Risk-Mosca_X+Y>Z-DC2626)
![No signup](https://img.shields.io/badge/No_signup-nothing_stored-334155)

<br/>

**🌐 Live:** **[ecdat.jmadhan.me](https://ecdat.jmadhan.me)**  ·  **📊 Deck:** **[/pitch](https://ecdat.jmadhan.me/pitch)**  ·  **💻 Source:** **[github.com/JMadhan1/ecdat](https://github.com/JMadhan1/ecdat)**

</div>

---

## ⚡ The 10‑second pitch

> A quantum computer powerful enough to break today's encryption is coming — and **you can't migrate what you can't see.** RSA, elliptic curves, old TLS and weak hashes are scattered across your code, dependencies and certificates, and nobody has the inventory.
>
> **Paste any public GitHub repo into ECDAT.** In seconds it finds every piece of quantum‑vulnerable cryptography, scores what's exposed *today*, grades your readiness **A–F**, and hands you the exact NIST fix — plus a CBOM, a SARIF report and a PDF. No install. No signup. Nothing stored.

**👉 Try it right now:** [ecdat.jmadhan.me/demo](https://ecdat.jmadhan.me/demo)

---

## 🎯 Why now

| | |
|---|---|
| **2031** | Hard US federal deadline — EO 14412 + OMB M‑26‑15 move agencies and contractors off RSA/ECC. CNSA 2.0 requires PQC by 2031. |
| **HNDL** | **Harvest Now, Decrypt Later** — adversaries steal encrypted data *today* and decrypt it once quantum hardware exists. Long‑lived secrets are already exposed. |
| **2030 → 2035** | NIST IR 8547: quantum‑vulnerable public‑key crypto is **deprecated after 2030, disallowed after 2035.** |

---

## ✨ What makes ECDAT different (not just `grep`)

🧠 **AST‑verified detection** — Python is tokenised and parsed; a finding is confirmed at the real **call site**, not a mention in a comment. On the public **paramiko** repo: **35 real findings, 0 comment false positives** (a naïve regex pass threw 9).

⏱️ **Mosca risk scoring** — every finding scored `0–1` and banded 🔴/🟡/🟢. We tell you what's **exposed today** (`X + Y > Z`), not just what's weak.

🏅 **A–F readiness grade** — one headline score for the whole repo, so leadership sees progress at a glance.

📅 **Compliance & timeline mapping** — each finding mapped to **NIST IR 8547 / CNSA 2.0 / SP 800‑131A** with its deprecation deadline. Auditor‑ready evidence.

🌍 **Multi‑language** — Python (AST) **+ Go, Java, C/OpenSSL, JavaScript/TypeScript** idioms.

🔁 **CI‑native** — a GitHub Action calls `/sarif` and uploads findings straight to your **Security tab**, so crypto can't drift between audits.

✅ **PQC‑aware** — ML‑KEM / ML‑DSA / SLH‑DSA (Kyber/Dilithium/SPHINCS+) are recognised as **green, already‑migrated** controls. A hybrid handshake reads as progress, not a red flag.

---

## 🧪 See it on real code

| Repo | What ECDAT finds |
|------|------------------|
| 🏦 **[JMadhan1/acme-ledger](https://ecdat.jmadhan.me/app?repo=https://github.com/JMadhan1/acme-ledger)** | A deliberately‑vulnerable fintech service — **25 findings, grade F**, across **Go, Java & Python**: RSA‑1024, ECDSA P‑256, MD5/SHA‑1, 3DES, RC4, TLS 1.0 — and ML‑KEM/ML‑DSA correctly flagged green. |
| 🔑 **[paramiko/paramiko](https://ecdat.jmadhan.me/app?repo=paramiko/paramiko)** | A real SSH library — RSA keygen, `ec.SECP256R1`, x25519 ECDH, SHA‑1/MD5/3DES, with its `mlkem768x25519` hybrid KEX flagged green. |
| 🔒 **[pyca/pyopenssl](https://ecdat.jmadhan.me/app?repo=pyca/pyopenssl)** | Certificate & TLS‑heavy codebase. |

> Click any row, then open a 🔴 finding → the drawer shows the **Mosca breakdown**, the **compliance deadline**, and the **exact NIST fix**.

---

## 🔄 How it works — one scan, four stages

```
   Scan                 Inventory              Score                 Fix
┌───────────┐       ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ code ∥    │  ──▶  │ CycloneDX 1.6│ ──▶ │ Mosca engine │ ──▶ │ ML‑KEM /     │
│ deps ∥    │       │ CBOM + SARIF │     │ X + Y > Z ?  │     │ ML‑DSA /     │
│ certs     │       │ 2.1.0        │     │ 🔴 🟡 🟢      │     │ AES‑256      │
└───────────┘       └──────────────┘     └──────────────┘     └──────────────┘
```

Three scanners (source · dependencies · certificates) merge into one finding stream, then score → recommend → display.

---

## 🚀 Drop it into CI

Add `.github/workflows/ecdat.yml` and quantum‑risk findings appear in your GitHub **Security** tab on every push — no secrets, no install:

```yaml
name: ECDAT post-quantum scan
on: [push, pull_request]
jobs:
  crypto-scan:
    runs-on: ubuntu-latest
    permissions: { security-events: write }
    steps:
      - run: curl -sSf "https://ecdat.jmadhan.me/sarif?repo=https://github.com/${{ github.repository }}" -o ecdat.sarif
      - uses: github/codeql-action/upload-sarif@v3
        with: { sarif_file: ecdat.sarif, category: ecdat }
```

---

## 🖥️ Run it locally

```powershell
cd ecdat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts\gen_cert.py          # plant the RSA-2048 demo cert
.venv\Scripts\python.exe -m uvicorn app:app --app-dir . --port 8000
```

Open **http://127.0.0.1:8000** — the landing page. Click a demo or paste a GitHub URL; the dashboard lives at `/app`.

**CLI:**
```powershell
.venv\Scripts\python.exe ecdat_scan.py demo_repo -o out   # writes out\findings.json + out\cbom.json
```

---

## 🔌 API

| Route | Purpose |
|-------|---------|
| `GET /` | **B2B landing page** — paste a public GitHub repo URL to scan |
| `GET /app` `[?repo=<github-url>]` | **React dashboard** — readiness grade, filters, per‑finding Mosca + compliance drawer |
| `GET /demo` | **Live demo page** — sample scan, real‑repo gallery, CI snippet |
| `GET /findings` `[?path=\|?repo=]` | ranked findings + summary (grade, bands, languages, compliance) |
| `GET /cbom` `[?path=\|?repo=]` | **CycloneDX 1.6** Cryptographic Bill of Materials |
| `GET /sarif` `[?path=\|?repo=]` | **SARIF 2.1.0** for GitHub code scanning / CI |
| `GET /report` `[?path=\|?repo=]` | one‑page **PDF** report (ReportLab) |
| `GET /healthz` | liveness |
| `?repo=<github-url>` | scan **any public GitHub repo** server‑side (tarball → temp dir, read‑only, file/time‑capped) |

Stateless & serverless (Vercel) — fetch read‑only, scan, return, discard. No login, no database.

---

## 📊 The Mosca model

`risk_score ∈ [0,1]` rises with data lifetime, criticality and exposure; it is **0 when not quantum‑vulnerable**. A finding is 🔴 **red** if classically broken **OR** (quantum‑vulnerable **AND** `X + Y > Z`), 🟡 **amber** if quantum‑vulnerable but shorter‑lived / deprecated, 🟢 **green** otherwise. Constants: `MIGRATION_YEARS=3` (Y), `CRQC_YEARS=7` (Z).

> The **ECDSA‑P256 15‑year signature** scores **0.91 / red / HNDL** — `X + Y = 18 > Z = 7`, exposed today. That's the headline card.

---

## 🗂️ Project layout

```
ecdat/
  app.py                  FastAPI (frozen contract) + /sarif + /demo
  ecdat_scan.py           CLI → findings.json + cbom.json
  ecdat_core/
    scanner.py            Stage 1 — code ∥ deps ∥ certs/TLS (Python AST + Go/Java/C/JS)
    cbom.py               Stage 2 — CycloneDX 1.6 CBOM
    risk.py               Stage 3 — Mosca risk_score + band + PQC map
    compliance.py         NIST IR 8547 / CNSA 2.0 mapping + A–F readiness grade
    sarif.py              SARIF 2.1.0 export
    report.py             Stage 4 — one-page PDF report (ReportLab)
    pipeline.py           run_scan() / build_cbom() / build_sarif()
    models.py             Finding dataclass (frozen schema)
  static/                 React dashboard + landing + demo (no build step, vendored, no CDN)
  demo_repo/              planted findings + ecdat_policy.json
```

---

<div align="center">

**One scan, and you have a quantum‑readiness program.**

🌐 **[ecdat.jmadhan.me](https://ecdat.jmadhan.me)** · A post‑quantum cryptography portfolio project · [github.com/JMadhan1/ecdat](https://github.com/JMadhan1/ecdat)

</div>
