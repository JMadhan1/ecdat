"""Fetch a public GitHub repository for scanning (serverless-safe).

No git binary and no writable project dir required: we download the repo
tarball over HTTPS with urllib and extract it under the system temp dir with
tarfile. ECDAT only ever *reads* the files (regex + ast.parse, which does not
execute code), so running an untrusted repo through it is safe. Guards:

  * github.com URLs only (no arbitrary SSRF — host is pinned to codeload.github.com)
  * tarball size cap (MAX_BYTES)
  * safe extraction (Python 3.12 `filter="data"` blocks path traversal & symlinks)
  * a small on-disk cache keyed by URL, so /findings, /cbom and /report in one
    session reuse the same download instead of fetching three times
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import tarfile
import tempfile
import urllib.error
import urllib.request

MAX_BYTES = 30 * 1024 * 1024  # 30 MB tarball cap
_CACHE_ROOT = os.path.join(tempfile.gettempdir(), "ecdat_repos")

# github.com/owner/repo[.git][/tree/branch]  — SSH or HTTPS forms
_GH_RE = re.compile(
    r"github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:/tree/([A-Za-z0-9_./-]+))?/?$",
    re.I,
)


class FetchError(Exception):
    """Raised with a user-facing message when a repo can't be fetched."""


def parse_github(url: str) -> tuple[str, str, str | None]:
    m = _GH_RE.search((url or "").strip())
    if not m:
        raise FetchError("Enter a public GitHub repo URL, e.g. https://github.com/pallets/flask")
    return m.group(1), m.group(2), m.group(3)


def _download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ECDAT-scanner"})
    with urllib.request.urlopen(req, timeout=15) as r:
        buf = io.BytesIO()
        total = 0
        while True:
            chunk = r.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_BYTES:
                raise FetchError("Repository is too large to scan live (>30 MB). Try a smaller repo.")
            buf.write(chunk)
        return buf.getvalue()


def _safe_extract(data: bytes, dest: str) -> None:
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        try:
            tar.extractall(dest, filter="data")  # Python 3.12+: blocks traversal & symlinks
        except TypeError:
            tar.extractall(dest)  # older Python fallback


def resolve_repo(url: str) -> tuple[str, str]:
    """Download (or reuse a cached copy of) a public GitHub repo.

    Returns (local_root_dir, "owner/repo"). The directory lives under the
    system temp dir; on serverless it is wiped when the container recycles.
    """
    owner, repo, branch = parse_github(url)
    label = f"{owner}/{repo}"
    key = hashlib.sha256(f"{owner}/{repo}@{branch or 'HEAD'}".encode()).hexdigest()[:16]
    cache_dir = os.path.join(_CACHE_ROOT, key)

    # reuse a warm cached extraction
    if os.path.isdir(cache_dir):
        inner = _inner_root(cache_dir)
        if inner:
            return inner, label

    candidates = []
    if branch:
        candidates.append(f"https://codeload.github.com/{owner}/{repo}/tar.gz/{branch}")
    candidates.append(f"https://codeload.github.com/{owner}/{repo}/tar.gz/HEAD")

    data, last = None, None
    for u in candidates:
        try:
            data = _download(u)
            break
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            last = e
            continue
    if data is None:
        raise FetchError(f"Couldn't fetch {label}. Is it a public repository? ({last})")

    os.makedirs(cache_dir, exist_ok=True)
    _safe_extract(data, cache_dir)
    inner = _inner_root(cache_dir)
    if not inner:
        raise FetchError(f"Downloaded {label} but found no files to scan.")
    return inner, label


def _inner_root(cache_dir: str) -> str | None:
    """GitHub tarballs extract to a single `owner-repo-<sha>/` dir; return it."""
    try:
        entries = [os.path.join(cache_dir, e) for e in os.listdir(cache_dir)]
    except OSError:
        return None
    dirs = [e for e in entries if os.path.isdir(e)]
    if len(dirs) == 1 and not any(os.path.isfile(e) for e in entries):
        return dirs[0]
    return cache_dir if entries else None
