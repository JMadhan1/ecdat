"""ECDAT - FastAPI backend.

Frozen API contract (per ECDAT System Architecture):
  POST /scan      {"path": "<repo>"}  -> run a scan, cache it, return summary
  GET  /findings  [?path=<repo>]      -> ranked findings + summary (cached)
  GET  /cbom      [?path=<repo>]      -> CycloneDX 1.6 CBOM download
  GET  /report    [?path=<repo>]      -> one-page report  (PDF implemented in Phase 2)
  GET  /healthz                       -> liveness
  GET  /                              -> Phase-1 server-rendered table (Phase 2 = React)

Aliases /api/scan and /api/cbom are kept for convenience.
"""
from __future__ import annotations

import json
import os

from fastapi import FastAPI, Body, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from ecdat_core import run_scan
from ecdat_core.pipeline import build_cbom
from ecdat_core import report as report_mod

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REPO = os.path.join(BASE_DIR, "demo_repo")
STATIC_DIR = os.path.join(BASE_DIR, "static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

app = FastAPI(title="ECDAT", version="0.1.0",
              description="Enterprise Cryptographic Discovery & Post-Quantum Readiness Analyzer")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# last scan result, keyed by absolute repo path
_CACHE: dict[str, dict] = {}


def _resolve(path: str | None) -> str:
    return os.path.abspath(path) if path else DEFAULT_REPO


def _get_or_scan(path: str | None) -> dict:
    repo = _resolve(path)
    if repo not in _CACHE:
        _CACHE[repo] = run_scan(repo)
    return _CACHE[repo]


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.post("/scan")
def scan(payload: dict = Body(default={})):
    repo = _resolve(payload.get("path"))
    result = run_scan(repo)        # always fresh on POST
    _CACHE[repo] = result
    return JSONResponse({"target": result["target"], "target_path": result["target_path"],
                         "generated": result["generated"], "summary": result["summary"]})


@app.get("/findings")
def findings(path: str | None = Query(default=None)):
    return JSONResponse(_get_or_scan(path))


@app.get("/cbom")
def cbom(path: str | None = Query(default=None)):
    doc = build_cbom(_resolve(path))
    return Response(content=json.dumps(doc, indent=2), media_type="application/json",
                    headers={"Content-Disposition": "attachment; filename=ecdat-cbom.json"})


@app.get("/report")
def report(request: Request, path: str | None = Query(default=None),
           format: str | None = Query(default=None)):
    """One-page report. PDF via ReportLab (Phase 2); print-optimised HTML fallback."""
    repo = _resolve(path)
    result = _get_or_scan(path)
    target = result["target"]

    if format != "html" and report_mod.reportlab_available():
        pdf = report_mod.build_report_pdf(repo)
        return Response(
            content=pdf, media_type="application/pdf",
            headers={"Content-Disposition":
                     f'attachment; filename="{report_mod.report_filename(target)}"'})

    # Fallback: a print-optimised HTML page the user prints to PDF (Ctrl+P).
    return templates.TemplateResponse("report.html", {"request": request, "r": result})


# --- convenience aliases ---
@app.get("/api/scan")
def api_scan(path: str | None = Query(default=None)):
    return JSONResponse(_get_or_scan(path))


@app.get("/api/cbom")
def api_cbom(path: str | None = Query(default=None)):
    return cbom(path)


@app.get("/", response_class=HTMLResponse)
def index():
    """Phase 2: the React dashboard (static SPA, consumes POST /scan + GET /findings)."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/legacy", response_class=HTMLResponse)
def legacy_dashboard(request: Request, path: str | None = Query(default=None)):
    """Phase 1 server-rendered Jinja table, kept as a zero-JS fallback."""
    result = run_scan(_resolve(path))
    return templates.TemplateResponse("dashboard.html", {"request": request, "r": result})
