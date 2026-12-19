"""ECDAT - FastAPI backend.

B2B flow (stateless, no storage, no login):
  * landing page at  GET /           -> paste a public GitHub repo URL
  * dashboard   at  GET /app         -> live findings for ?repo=<github-url> (or the demo)

API (all accept ?repo=<github-url>, ?path=<local>, or nothing = bundled demo):
  POST /scan      {"repo_url": "..."}   -> run a scan, return summary
  GET  /findings                        -> ranked findings + summary (full scan result)
  GET  /cbom                            -> CycloneDX 1.6 CBOM download
  GET  /report                          -> one-page PDF report (ReportLab)
  GET  /healthz                         -> liveness

Custom repos are fetched server-side as a tarball into the system temp dir and
scanned read-only (see ecdat_core/fetch.py). A file/time cap keeps live scans
inside the serverless function timeout.
"""
from __future__ import annotations

import json
import os

from fastapi import FastAPI, Body, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from ecdat_core import run_scan, fetch
from ecdat_core.pipeline import build_cbom, build_sarif
from ecdat_core import report as report_mod

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REPO = os.path.join(BASE_DIR, "demo_repo")
STATIC_DIR = os.path.join(BASE_DIR, "static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# Live-scan caps so a custom repo stays inside the serverless function timeout.
HOSTED_LIMITS = {"max_source_files": 400, "time_budget_s": 7.0}

app = FastAPI(title="ECDAT", version="0.2.0",
              description="Enterprise Cryptographic Discovery & Post-Quantum Readiness Analyzer")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _target(path: str | None, repo: str | None):
    """Resolve the scan target. Returns (local_dir, label, limits).

    Raises fetch.FetchError (handled by callers) when a repo URL can't be fetched.
    """
    if repo:
        root, label = fetch.resolve_repo(repo)
        return root, label, HOSTED_LIMITS
    if path:
        p = os.path.abspath(path)
        return p, os.path.basename(p.rstrip("/\\")) or p, None
    return DEFAULT_REPO, "demo_repo", None


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.post("/scan")
def scan(payload: dict = Body(default={})):
    repo = payload.get("repo_url") or payload.get("repo")
    try:
        root, label, limits = _target(payload.get("path"), repo)
        result = run_scan(root, limits=limits, target_label=label)
    except fetch.FetchError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    return JSONResponse({"target": result["target"], "target_path": result.get("target_path", ""),
                         "generated": result["generated"], "summary": result["summary"],
                         "scan": result.get("scan", {})})


@app.get("/findings")
def findings(path: str | None = Query(default=None), repo: str | None = Query(default=None)):
    try:
        root, label, limits = _target(path, repo)
        return JSONResponse(run_scan(root, limits=limits, target_label=label))
    except fetch.FetchError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


@app.get("/cbom")
def cbom(path: str | None = Query(default=None), repo: str | None = Query(default=None)):
    try:
        root, label, limits = _target(path, repo)
        doc = build_cbom(root, limits=limits, target_label=label)
    except fetch.FetchError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    fname = f"ecdat-cbom-{label.replace('/', '-')}.json"
    return Response(content=json.dumps(doc, indent=2), media_type="application/json",
                    headers={"Content-Disposition": f"attachment; filename={fname}"})


@app.get("/sarif")
def sarif(path: str | None = Query(default=None), repo: str | None = Query(default=None)):
    """SARIF 2.1.0 export for GitHub code scanning / CI gating."""
    try:
        root, label, limits = _target(path, repo)
        doc = build_sarif(root, limits=limits, target_label=label)
    except fetch.FetchError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    fname = f"ecdat-{label.replace('/', '-')}.sarif"
    return Response(content=json.dumps(doc, indent=2), media_type="application/sarif+json",
                    headers={"Content-Disposition": f"attachment; filename={fname}"})


@app.get("/report")
def report(request: Request, path: str | None = Query(default=None),
           repo: str | None = Query(default=None), format: str | None = Query(default=None)):
    """One-page report. PDF via ReportLab; print-optimised HTML fallback."""
    try:
        root, label, limits = _target(path, repo)
    except fetch.FetchError as e:
        return JSONResponse({"error": str(e)}, status_code=400)

    if format != "html" and report_mod.reportlab_available():
        pdf = report_mod.build_report_pdf(root, limits=limits, target_label=label)
        return Response(
            content=pdf, media_type="application/pdf",
            headers={"Content-Disposition":
                     f'attachment; filename="{report_mod.report_filename(label)}"'})

    result = run_scan(root, limits=limits, target_label=label)
    return templates.TemplateResponse("report.html", {"request": request, "r": result})


# --- convenience aliases ---
@app.get("/api/scan")
def api_scan(path: str | None = Query(default=None), repo: str | None = Query(default=None)):
    try:
        root, label, limits = _target(path, repo)
        return JSONResponse(run_scan(root, limits=limits, target_label=label))
    except fetch.FetchError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


@app.get("/api/cbom")
def api_cbom(path: str | None = Query(default=None), repo: str | None = Query(default=None)):
    return cbom(path, repo)


# --- pages ---
@app.get("/", response_class=HTMLResponse)
def landing():
    """B2B landing page: paste a public GitHub repo URL to scan."""
    return FileResponse(os.path.join(STATIC_DIR, "landing.html"))


@app.get("/app", response_class=HTMLResponse)
def dashboard():
    """The live dashboard SPA (consumes GET /findings?repo=...)."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/demo", response_class=HTMLResponse)
def demo():
    """Demo showcase: a live sample scan inline, plus a gallery of real repos to scan."""
    return FileResponse(os.path.join(STATIC_DIR, "demo.html"))


@app.get("/pitch")
def pitch():
    """Download the ECDAT pitch deck (.pptx)."""
    return FileResponse(
        os.path.join(STATIC_DIR, "ECDAT_Pitch_Deck.pptx"),
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        filename="ECDAT_Pitch_Deck.pptx",
    )


@app.get("/legacy", response_class=HTMLResponse)
def legacy_dashboard(request: Request, path: str | None = Query(default=None),
                     repo: str | None = Query(default=None)):
    """Phase 1 server-rendered Jinja table, kept as a zero-JS fallback."""
    try:
        root, label, limits = _target(path, repo)
        result = run_scan(root, limits=limits, target_label=label)
    except fetch.FetchError as e:
        return HTMLResponse(f"<p style='font-family:sans-serif;padding:2rem'>Scan failed: {e}</p>", status_code=400)
    return templates.TemplateResponse("dashboard.html", {"request": request, "r": result})
