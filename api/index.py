"""Vercel serverless entrypoint.

Vercel's @vercel/python runtime detects the ASGI `app` object and serves it.
We add the repo root to sys.path so `app.py` (and `ecdat_core/`, `static/`,
`templates/`, `demo_repo/`) import and resolve exactly as they do locally.

Statelessness note: the dashboard calls POST /scan then GET /findings. On a cold
serverless invocation the in-memory cache may be empty, but GET /findings falls
back to an on-demand scan of the bundled demo_repo (~130 ms deterministic), so
the hosted demo works without any shared state.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import app  # noqa: E402,F401  (Vercel serves this ASGI `app`)
