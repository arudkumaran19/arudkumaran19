#!/usr/bin/env python3
"""Generate a deterministic Codebase Engineering Scorecard SVG from live repos.

Scans both public and private non-fork, non-archived repositories owned by
(or collaborated on by) the GitHub user via the GitHub REST & GraphQL APIs.
Measures verifiable engineering signals across four domains:
  1. Logic & Verification (test suites, strict typing, CI/CD workflows)
  2. Security & Integrity (RLS/RBAC, Argon2id/bcrypt/SHA-256, locking, hygiene)
  3. System Design & Architecture (DB migrations, Docker/multi-service, contracts)
  4. UI/UX Engineering (component frameworks, a11y attributes, responsive/validation)

Outputs aggregated, privacy-preserving metrics to:
  - assets/analytics-codebase.svg
"""

from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import math
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from xml.sax.saxutils import escape

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import generate_analytics as ga  # noqa: E402

ASSETS_DIR = ga.ASSETS_DIR
USERNAME = ga.USERNAME

# Profile README repo contains no application codebase; exclude from code signal denominator.
NON_CODE_REPOS = {"arudkumaran19"}

# High-signal file extensions for targeted content inspection (kept small for API efficiency).
INSPECTABLE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".java", ".cs", ".dart", ".sql",
    ".yml", ".yaml", ".json", ".toml", ".md",
}

MIN_CODEBASE_FILES = 5
MAX_FILE_BYTES = 120_000

# Regexes for tree-level detection
TEST_FILE_RE = re.compile(
    r"(^|/)(tests?|__tests__|spec)/|"
    r"(^|/)(test_[^/]+\.py|[^/]+_test\.py|[^/]+\.(test|spec)\.(ts|tsx|js|jsx)|"
    r"[^/]+Tests?\.java|[^/]+Tests?\.cs|[^/]+_test\.dart)$",
    re.IGNORECASE,
)
CI_WORKFLOW_RE = re.compile(r"^\.github/workflows/[^/]+\.(yml|yaml)$", re.IGNORECASE)
MIGRATION_PATH_RE = re.compile(
    r"(^|/)(migrations?|alembic|flyway|prisma/migrations)/|(^|/)V\d+__[^/]+\.sql$",
    re.IGNORECASE,
)
DOCKER_PATH_RE = re.compile(r"(^|/)(Dockerfile(\.[^/]+)?|docker-compose\.ya?ml|compose\.ya?ml)$", re.IGNORECASE)
ADR_DOC_RE = re.compile(r"(^|/)(adr|adrs|architecture|openapi|swagger)[^/]*\.(md|ya?ml|json)$", re.IGNORECASE)
UI_FILE_RE = re.compile(r"\.(tsx|jsx|dart|html|css|scss)$|(^|/)tailwind\.config\.", re.IGNORECASE)

# Regexes for content-level detection
PATTERNS = {
    # Logic & Typing
    "pytest_or_test": re.compile(r"\b(pytest|unittest|vitest|jest|junit|@Test|#\[cfg\(test\)\]|flutter_test)\b", re.IGNORECASE),
    "strict_typing": re.compile(r'("strict"\s*:\s*true|\bBaseModel\b|\bmypy\b|\bpyright\b)', re.IGNORECASE),
    # Security & Integrity
    "rls_or_rbac": re.compile(r"(ROW\s+LEVEL\s+SECURITY|CREATE\s+POLICY|\bRBAC\b|@PreAuthorize|\[Authorize\]|\bRequireRole\b|\bHasRole\b)", re.IGNORECASE),
    "crypto_auth": re.compile(r"\b(argon2|bcrypt|sha-?256|hashlib|MessageDigest|hmac|csrf|jwt|bearer)\b", re.IGNORECASE),
    "concurrency_lock": re.compile(r"(FOR\s+UPDATE|\bidempoten\w*|\bSELECT\s+.*?\s+FOR\s+UPDATE\b|IsolationLevel|Serializable)", re.IGNORECASE),
    # System Design & Architecture
    "db_migration_sql": re.compile(r"\b(CREATE\s+TABLE|ALTER\s+TABLE|alembic|flyway|CREATE\s+INDEX)\b", re.IGNORECASE),
    "async_or_realtime": re.compile(r"\b(asyncio|FastAPI|tokio|axum|SignalR|Socket\.IO|WebSocket|@Async)\b", re.IGNORECASE),
    "api_contract": re.compile(r"\b(openapi|swagger|jsonschema|BaseModel|@RestController|\[ApiController\])\b", re.IGNORECASE),
    # UI/UX
    "a11y": re.compile(r"\b(aria-[a-z]+|role=|Semantics\(|alt=)\b", re.IGNORECASE),
    "responsive_or_validation": re.compile(r"(@media\s*\(|sm:|md:|lg:|zod|react-hook-form|MediaQuery|LayoutBuilder|FormState)", re.IGNORECASE),
}


def rest_get_json(
    url: str,
    token: str,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> Any:
    """Perform an authenticated GitHub REST GET request and return parsed JSON."""
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "arudkumaran19-codebase-scorecard/1.0",
        },
        method="GET",
    )
    with opener(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_repo_tree(
    owner_repo: str,
    branch: str,
    token: str,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> list[dict[str, Any]]:
    """Fetch recursive git tree for a repository default branch."""
    encoded_branch = urllib.parse.quote(branch, safe="")
    url = f"https://api.github.com/repos/{owner_repo}/git/trees/{encoded_branch}?recursive=1"
    try:
        data = rest_get_json(url, token, opener=opener)
        return [item for item in data.get("tree", []) if item.get("type") == "blob"]
    except urllib.error.HTTPError as exc:
        if exc.code in (404, 409):  # 409 = empty repo
            return []
        raise


def fetch_file_text(
    owner_repo: str,
    path: str,
    token: str,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> str:
    """Fetch a single file's UTF-8 text from GitHub Contents API."""
    encoded_path = urllib.parse.quote(path, safe="/")
    url = f"https://api.github.com/repos/{owner_repo}/contents/{encoded_path}"
    try:
        data = rest_get_json(url, token, opener=opener)
    except urllib.error.HTTPError:
        return ""
    if isinstance(data, list) or data.get("encoding") != "base64":
        return ""
    raw_b64 = data.get("content", "")
    try:
        return base64.b64decode(raw_b64).decode("utf-8", errors="ignore")
    except Exception:
        return ""


def _prioritize_files_for_inspection(blobs: list[dict[str, Any]]) -> list[str]:
    """Select balanced high-signal files across manifests, security, backend, UI, and tests."""
    manifests: list[str] = []
    security_and_mig: list[str] = []
    backend_arch: list[str] = []
    ui_files: list[str] = []
    test_files: list[str] = []

    for item in blobs:
        path = item.get("path", "")
        size = int(item.get("size") or 0)
        if not path or size <= 0 or size > MAX_FILE_BYTES:
            continue
        lower = path.lower()
        if any(skip in lower for skip in ("node_modules/", "dist/", "build/", ".next/", "venv/", "__pycache__/", "target/")):
            continue
        ext = Path(lower).suffix
        if ext not in INSPECTABLE_EXTENSIONS:
            continue

        name = Path(lower).name
        if name in ("package.json", "pyproject.toml", "tsconfig.json", "cargo.toml", "pom.xml", "pubspec.yaml"):
            manifests.append(path)
        elif MIGRATION_PATH_RE.search(path) or any(
            k in lower for k in ("security", "auth", "rls", "audit", "lock", "policy", "middleware", "guard", "csrf", "jwt", "program.cs")
        ):
            security_and_mig.append(path)
        elif TEST_FILE_RE.search(path):
            test_files.append(path)
        elif UI_FILE_RE.search(path):
            ui_files.append(path)
        elif any(k in lower for k in ("schema", "model", "service", "controller", "router", "state", "agent", "graph")):
            backend_arch.append(path)

    selected: list[str] = []
    for bucket, limit in (
        (manifests, 3),
        (security_and_mig, 6),
        (backend_arch, 4),
        (ui_files, 4),
        (test_files, 2),
    ):
        for p in sorted(bucket)[:limit]:
            if p not in selected:
                selected.append(p)
    return selected


def analyze_repository_signals(
    repo: dict[str, Any],
    blobs: list[dict[str, Any]],
    sampled_contents: dict[str, str],
) -> dict[str, Any]:
    """Analyze a single repository's tree and sampled file contents for domain signals."""
    paths = [b.get("path", "") for b in blobs]
    combined_text = "\n".join(sampled_contents.values())
    langs = {
        edge["node"]["name"]
        for edge in (repo.get("languages") or {}).get("edges", [])
        if edge.get("node", {}).get("name")
    }

    # 1. Logic & Verification
    test_files = [p for p in paths if TEST_FILE_RE.search(p)]
    has_ci = any(CI_WORKFLOW_RE.search(p) for p in paths)
    has_tests = bool(test_files) or bool(PATTERNS["pytest_or_test"].search(combined_text))
    has_strict_types = bool(
        langs & {"Rust", "Java", "C#", "TypeScript", "Dart"}
        or PATTERNS["strict_typing"].search(combined_text)
    )

    # 2. Security & Integrity
    has_rls_rbac = bool(PATTERNS["rls_or_rbac"].search(combined_text))
    has_crypto_auth = bool(PATTERNS["crypto_auth"].search(combined_text))
    has_concurrency_lock = bool(PATTERNS["concurrency_lock"].search(combined_text))
    has_gitignore = any(Path(p).name == ".gitignore" for p in paths)
    has_env_leak = any(Path(p).name == ".env" for p in paths)
    has_security_controls = has_rls_rbac or has_crypto_auth or has_concurrency_lock

    # 3. System Design & Architecture
    migration_files = [p for p in paths if MIGRATION_PATH_RE.search(p)]
    has_migrations = bool(migration_files) or bool(PATTERNS["db_migration_sql"].search(combined_text))
    has_docker = any(DOCKER_PATH_RE.search(p) for p in paths)
    has_adr_or_contract = any(ADR_DOC_RE.search(p) for p in paths) or bool(PATTERNS["api_contract"].search(combined_text))
    has_async_realtime = bool(PATTERNS["async_or_realtime"].search(combined_text))
    is_polyglot = len(langs) >= 2
    has_architecture_signals = has_migrations or has_docker or has_adr_or_contract or is_polyglot

    # 4. UI/UX Engineering
    ui_files = [p for p in paths if UI_FILE_RE.search(p)]
    is_ui_repo = bool(ui_files) or bool(langs & {"TypeScript", "JavaScript", "Dart", "HTML", "CSS"})
    has_a11y = bool(PATTERNS["a11y"].search(combined_text))
    has_responsive_val = bool(PATTERNS["responsive_or_validation"].search(combined_text))
    has_ui_engineering = is_ui_repo and (len(ui_files) >= 2 or has_a11y or has_responsive_val)

    return {
        "is_private": bool(repo.get("isPrivate")),
        "total_files": len(paths),
        "test_file_count": len(test_files),
        "migration_file_count": len(migration_files),
        "ui_file_count": len(ui_files),
        "has_tests": has_tests,
        "has_ci": has_ci,
        "has_strict_types": has_strict_types,
        "has_rls_rbac": has_rls_rbac,
        "has_crypto_auth": has_crypto_auth,
        "has_concurrency_lock": has_concurrency_lock,
        "has_security_controls": has_security_controls,
        "has_clean_hygiene": has_gitignore and not has_env_leak,
        "has_migrations": has_migrations,
        "has_docker": has_docker,
        "has_adr_or_contract": has_adr_or_contract,
        "has_async_realtime": has_async_realtime,
        "has_architecture_signals": has_architecture_signals,
        "is_ui_repo": is_ui_repo,
        "has_ui_engineering": has_ui_engineering,
        "has_a11y": has_a11y,
        "has_responsive_val": has_responsive_val,
    }


def aggregate_codebase_metrics(
    repo_analyses: list[dict[str, Any]],
    auth_scope: str,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Aggregate per-repository signal analyses into domain scorecard metrics."""
    now = now_utc or datetime.now(timezone.utc)
    total = len(repo_analyses)
    public_count = sum(1 for r in repo_analyses if not r["is_private"])
    private_count = sum(1 for r in repo_analyses if r["is_private"])
    ui_repos = sum(1 for r in repo_analyses if r["is_ui_repo"])

    def pct(num: int, den: int) -> int:
        return round((num / den) * 100) if den > 0 else 0

    tests_repos = sum(1 for r in repo_analyses if r["has_tests"])
    ci_repos = sum(1 for r in repo_analyses if r["has_ci"])
    typed_repos = sum(1 for r in repo_analyses if r["has_strict_types"])
    total_test_files = sum(r["test_file_count"] for r in repo_analyses)

    sec_repos = sum(1 for r in repo_analyses if r["has_security_controls"])
    rls_repos = sum(1 for r in repo_analyses if r["has_rls_rbac"])
    crypto_repos = sum(1 for r in repo_analyses if r["has_crypto_auth"])
    lock_repos = sum(1 for r in repo_analyses if r["has_concurrency_lock"])
    hygiene_repos = sum(1 for r in repo_analyses if r["has_clean_hygiene"])

    arch_repos = sum(1 for r in repo_analyses if r["has_architecture_signals"])
    mig_repos = sum(1 for r in repo_analyses if r["has_migrations"])
    docker_repos = sum(1 for r in repo_analyses if r["has_docker"])
    contract_repos = sum(1 for r in repo_analyses if r["has_adr_or_contract"])
    async_repos = sum(1 for r in repo_analyses if r["has_async_realtime"])
    total_mig_files = sum(r["migration_file_count"] for r in repo_analyses)

    ui_eng_repos = sum(1 for r in repo_analyses if r["has_ui_engineering"])
    a11y_repos = sum(1 for r in repo_analyses if r["has_a11y"])
    resp_repos = sum(1 for r in repo_analyses if r["has_responsive_val"])
    total_ui_files = sum(r["ui_file_count"] for r in repo_analyses)

    return {
        "auth_scope": auth_scope,
        "generated_date": now.strftime("%Y-%m-%d"),
        "total_scanned": total,
        "public_scanned": public_count,
        "private_scanned": private_count,
        "total_files": sum(r["total_files"] for r in repo_analyses),
        "logic": {
            "covered_repos": tests_repos,
            "pct": pct(tests_repos, total),
            "typed_repos": typed_repos,
            "ci_repos": ci_repos,
            "test_files": total_test_files,
        },
        "security": {
            "covered_repos": sec_repos,
            "pct": pct(sec_repos, total),
            "rls_repos": rls_repos,
            "crypto_repos": crypto_repos,
            "lock_repos": lock_repos,
            "hygiene_repos": hygiene_repos,
        },
        "architecture": {
            "covered_repos": arch_repos,
            "pct": pct(arch_repos, total),
            "mig_repos": mig_repos,
            "docker_repos": docker_repos,
            "contract_repos": contract_repos,
            "async_repos": async_repos,
            "mig_files": total_mig_files,
        },
        "uiux": {
            "ui_repos": ui_repos,
            "covered_repos": ui_eng_repos,
            "pct": pct(ui_eng_repos, ui_repos),
            "a11y_repos": a11y_repos,
            "resp_repos": resp_repos,
            "ui_files": total_ui_files,
        },
    }


def _radar_point(cx: float, cy: float, radius: float, idx: int, total_axes: int = 6) -> tuple[float, float]:
    """Compute (x, y) on a clockwise radar axis starting at -90 degrees (top)."""
    angle = math.radians(-90 + idx * (360.0 / total_axes))
    return (cx + radius * math.cos(angle), cy + radius * math.sin(angle))


def render_codebase_scorecard_svg(m: dict[str, Any]) -> str:
    """Render the 900x356 Codebase Engineering Evidence Radar & Scorecard SVG."""
    total = m["total_scanned"]
    logic = m["logic"]
    sec = m["security"]
    arch = m["architecture"]
    ui = m["uiux"]

    typing_pct = round((logic["typed_repos"] / total) * 100) if total > 0 else 0
    hygiene_pct = round((sec["hygiene_repos"] / total) * 100) if total > 0 else 0

    axes = [
        ("LOGIC & TESTS", logic["pct"], "#8B5CF6"),
        ("TYPE SAFETY", typing_pct, "#A78BFA"),
        ("SECURITY", sec["pct"], "#14B8A6"),
        ("SYSTEM DESIGN", arch["pct"], "#3B82F6"),
        ("HYGIENE", hygiene_pct, "#10B981"),
        ("UI / UX", ui["pct"], "#F59E0B"),
    ]

    cx, cy, max_r = 217.0, 194.0, 74.0

    # Concentric hexagon grid rings (25%, 50%, 75%, 100%)
    rings_svg: list[str] = []
    for frac in (0.25, 0.50, 0.75, 1.0):
        pts = " ".join(
            f"{_radar_point(cx, cy, max_r * frac, i)[0]:.1f},{_radar_point(cx, cy, max_r * frac, i)[1]:.1f}"
            for i in range(6)
        )
        stroke_op = "0.85" if frac == 1.0 else "0.45"
        rings_svg.append(
            f'<polygon points="{pts}" fill="none" stroke="#1E293B" stroke-width="1" stroke-opacity="{stroke_op}" />'
        )

    # Radial spokes
    spokes_svg: list[str] = []
    for i in range(6):
        px, py = _radar_point(cx, cy, max_r, i)
        spokes_svg.append(
            f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{px:.1f}" y2="{py:.1f}" stroke="#1E293B" stroke-width="1" stroke-opacity="0.7" />'
        )

    # Data polygon + vertices
    data_pts_list: list[tuple[float, float]] = []
    vertices_svg: list[str] = []
    for i, (_, pct_val, color) in enumerate(axes):
        r_val = max(6.0, max_r * (max(0, min(100, pct_val)) / 100.0))
        vx, vy = _radar_point(cx, cy, r_val, i)
        data_pts_list.append((vx, vy))
        vertices_svg.append(
            f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="4" fill="#090D16" stroke="{color}" stroke-width="2" />'
        )
    data_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in data_pts_list)

    # Axis labels cleanly positioned outside the 100% ring
    label_specs = [
        (217, 98, "middle", f"LOGIC &amp; TESTS &#183; {logic['pct']}%", "#C4B5FD"),
        (294, 144, "start", f"TYPING &#183; {typing_pct}%", "#DDD6FE"),
        (294, 246, "start", f"SECURITY &#183; {sec['pct']}%", "#5EEAD4"),
        (217, 294, "middle", f"SYSTEM DESIGN &#183; {arch['pct']}%", "#93C5FD"),
        (140, 246, "end", f"HYGIENE &#183; {hygiene_pct}%", "#6EE7B7"),
        (140, 144, "end", f"UI / UX &#183; {ui['pct']}%", "#FCD34D"),
    ]
    labels_svg = [
        f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" fill="{col}" '
        f'font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">{txt}</text>'
        for lx, ly, anchor, txt, col in label_specs
    ]

    scope_label = escape(f"{m['auth_scope']} · {m['generated_date']} UTC")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 356" width="100%" role="img"
     aria-label="Codebase Engineering Radar Chart and Evidence Scorecard across {total} active repositories">
  <title>Codebase Engineering Radar — Logic, Typing, Security, System Design, Hygiene, UI/UX</title>
  <desc>Hexagonal radar chart and deterministic evidence breakdown across {total} repositories ({m['public_scanned']} public, {m['private_scanned']} private).</desc>
  <defs>
    <clipPath id="cb-clip">
      <rect x="1" y="1" width="898" height="354" rx="14" />
    </clipPath>
    <linearGradient id="cb-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#090D16" />
      <stop offset="100%" stop-color="#0B1120" />
    </linearGradient>
    <linearGradient id="radar-fill" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.38" />
      <stop offset="50%" stop-color="#3B82F6" stop-opacity="0.28" />
      <stop offset="100%" stop-color="#14B8A6" stop-opacity="0.35" />
    </linearGradient>
    <linearGradient id="cb-vi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#19103D" /><stop offset="100%" stop-color="#111827" />
    </linearGradient>
    <linearGradient id="cb-te" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#09241E" /><stop offset="100%" stop-color="#111827" />
    </linearGradient>
    <linearGradient id="cb-bl" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0A1B3D" /><stop offset="100%" stop-color="#111827" />
    </linearGradient>
    <linearGradient id="cb-am" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#261804" /><stop offset="100%" stop-color="#111827" />
    </linearGradient>
  </defs>

  <g clip-path="url(#cb-clip)">
    <rect width="900" height="356" fill="url(#cb-bg)" />
    <rect x="1" y="1" width="898" height="3.5" fill="#8B5CF6" />

    <text x="24" y="32" fill="#C4B5FD" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="0.9">
      CODEBASE EVIDENCE RADAR // LOGIC · SECURITY · SYSTEM DESIGN · UI/UX
    </text>
    <rect x="592" y="15" width="284" height="22" rx="6" fill="#111827" stroke="#1E293B" stroke-width="1" />
    <circle cx="606" cy="26" r="3.2" fill="#10B981" />
    <text x="617" y="30" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="9.5" font-weight="600">{scope_label}</text>

    <!-- Left Panel: 6-Axis Radar Chart -->
    <rect x="24" y="48" width="386" height="275" rx="11" fill="#0E1422" stroke="#1E293B" stroke-width="1.2" />
    <text x="40" y="69" fill="#E2E8F0" font-family="ui-monospace, monospace" font-size="10" font-weight="700" letter-spacing="0.5">
      CAPABILITY RADAR <tspan fill="#64748B">(% REPO COVERAGE)</tspan>
    </text>
    {''.join(rings_svg)}
    {''.join(spokes_svg)}
    <text x="221" y="156" fill="#475569" font-family="ui-monospace, monospace" font-size="8">50%</text>
    <text x="221" y="123" fill="#475569" font-family="ui-monospace, monospace" font-size="8">100%</text>
    <polygon points="{data_pts}" fill="url(#radar-fill)" stroke="#2DD4BF" stroke-width="2" stroke-linejoin="round" />
    {''.join(vertices_svg)}
    {''.join(labels_svg)}

    <!-- Right Panel: 4 Verified Evidence Cards -->
    <!-- Card 1: Logic & Verification -->
    <rect x="426" y="48" width="450" height="62" rx="10" fill="url(#cb-vi)" stroke="#8B5CF6" stroke-opacity="0.45" stroke-width="1.1" />
    <rect x="426" y="48" width="4" height="62" rx="2" fill="#8B5CF6" />
    <text x="442" y="67" fill="#C4B5FD" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">01 // LOGIC &amp; VERIFICATION</text>
    <text x="860" y="67" text-anchor="end" fill="#F8FAFC" font-family="ui-monospace, monospace" font-size="10.5" font-weight="700">{logic['covered_repos']}/{total} tested ({logic['pct']}%)</text>
    <text x="442" y="85" fill="#E2E8F0" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="600">
      {logic['test_files']} test files &#183; {logic['typed_repos']}/{total} strict-typed &#183; {logic['ci_repos']} CI workflows
    </text>
    <text x="442" y="101" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9">
      pytest · unittest · Vitest · JUnit · cargo test · TS strict
    </text>

    <!-- Card 2: Security & Integrity -->
    <rect x="426" y="119" width="450" height="62" rx="10" fill="url(#cb-te)" stroke="#14B8A6" stroke-opacity="0.45" stroke-width="1.1" />
    <rect x="426" y="119" width="4" height="62" rx="2" fill="#14B8A6" />
    <text x="442" y="138" fill="#5EEAD4" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">02 // SECURITY &amp; DATA INTEGRITY</text>
    <text x="860" y="138" text-anchor="end" fill="#F8FAFC" font-family="ui-monospace, monospace" font-size="10.5" font-weight="700">{sec['covered_repos']}/{total} hardened ({sec['pct']}%)</text>
    <text x="442" y="156" fill="#E2E8F0" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="600">
      {sec['rls_repos']} RLS/RBAC &#183; {sec['crypto_repos']} crypto/auth &#183; {sec['lock_repos']} row-lock &#183; {sec['hygiene_repos']}/{total} .gitignore
    </text>
    <text x="442" y="172" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9">
      FORCE RLS · Argon2id/bcrypt · SHA-256 · FOR UPDATE
    </text>

    <!-- Card 3: System Design & Architecture -->
    <rect x="426" y="190" width="450" height="62" rx="10" fill="url(#cb-bl)" stroke="#3B82F6" stroke-opacity="0.45" stroke-width="1.1" />
    <rect x="426" y="190" width="4" height="62" rx="2" fill="#3B82F6" />
    <text x="442" y="209" fill="#93C5FD" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">03 // SYSTEM DESIGN &amp; ARCHITECTURE</text>
    <text x="860" y="209" text-anchor="end" fill="#F8FAFC" font-family="ui-monospace, monospace" font-size="10.5" font-weight="700">{arch['covered_repos']}/{total} architected ({arch['pct']}%)</text>
    <text x="442" y="227" fill="#E2E8F0" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="600">
      {arch['mig_repos']} migrations ({arch['mig_files']} files) &#183; {arch['docker_repos']} Docker &#183; {arch['contract_repos']} contracts
    </text>
    <text x="442" y="243" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9">
      Flyway · Alembic · Compose · OpenAPI · {arch['async_repos']} async backends
    </text>

    <!-- Card 4: UI/UX Engineering -->
    <rect x="426" y="261" width="450" height="62" rx="10" fill="url(#cb-am)" stroke="#F59E0B" stroke-opacity="0.45" stroke-width="1.1" />
    <rect x="426" y="261" width="4" height="62" rx="2" fill="#F59E0B" />
    <text x="442" y="280" fill="#FCD34D" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">04 // UI/UX &amp; CLIENT ENGINEERING</text>
    <text x="860" y="280" text-anchor="end" fill="#F8FAFC" font-family="ui-monospace, monospace" font-size="10.5" font-weight="700">{ui['covered_repos']}/{ui['ui_repos']} UI repos ({ui['pct']}%)</text>
    <text x="442" y="298" fill="#E2E8F0" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="600">
      {ui['ui_files']} UI files &#183; {ui['a11y_repos']}/{ui['ui_repos']} a11y attributes &#183; {ui['resp_repos']}/{ui['ui_repos']} responsive/validated
    </text>
    <text x="442" y="314" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9">
      React · Flutter · Tailwind · aria-* · LayoutBuilder · schema forms
    </text>

    <text x="24" y="343" fill="#64748B" font-family="system-ui, -apple-system, sans-serif" font-size="9.5">
      Deterministic scan across {total} active codebases ({m['public_scanned']} public, {m['private_scanned']} private; {m['total_files']:,} indexed files). Aggregated counts only; private repo names withheld.
    </text>
  </g>
  <rect x="1" y="1" width="898" height="354" rx="14" fill="none" stroke="#1E293B" stroke-width="1.3" />
</svg>
'''


def scan_repositories(
    token: str,
    username: str = USERNAME,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> tuple[list[dict[str, Any]], str]:
    """Fetch user's active non-fork non-archived codebases and scan tree + key file signals."""
    user = ga.fetch_user_with_pagination(token, username, opener=opener)
    nodes = user.get("repositories", {}).get("nodes", [])

    active_repos = [
        r for r in nodes
        if not r.get("isFork")
        and not r.get("isArchived")
        and r.get("name", "").lower() not in NON_CODE_REPOS
    ]
    has_private = any(r.get("isPrivate") for r in active_repos)
    auth_scope = "PUBLIC + PRIVATE" if has_private else "PUBLIC ONLY"

    def _scan_one(repo: dict[str, Any]) -> dict[str, Any] | None:
        owner_repo = repo.get("nameWithOwner")
        branch_ref = repo.get("defaultBranchRef")
        if not owner_repo or not branch_ref:
            return None
        branch_name = branch_ref.get("name") or "main"
        blobs = fetch_repo_tree(owner_repo, branch_name, token, opener=opener)
        if len(blobs) < MIN_CODEBASE_FILES:
            return None
        targets = _prioritize_files_for_inspection(blobs)
        sampled: dict[str, str] = {}
        with ThreadPoolExecutor(max_workers=5) as file_pool:
            futs = {
                file_pool.submit(fetch_file_text, owner_repo, path, token, opener): path
                for path in targets
            }
            for fut in as_completed(futs):
                path = futs[fut]
                text = fut.result()
                if text:
                    sampled[path] = text
        return analyze_repository_signals(repo, blobs, sampled)

    analyses: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=4) as repo_pool:
        for res in repo_pool.map(_scan_one, active_repos):
            if res is not None:
                analyses.append(res)

    return analyses, auth_scope


def run_scorecard(
    assets_dir: Path = ASSETS_DIR,
    soft_fail: bool = False,
    allow_public_only: bool = False,
    dry_run: bool = False,
) -> int:
    """Execute end-to-end codebase signal scan, SVG validation, and atomic write."""
    try:
        token = ga.resolve_token()
        analyses, auth_scope = scan_repositories(token, USERNAME)
    except (ga.AnalyticsFetchError, urllib.error.URLError, urllib.error.HTTPError) as exc:
        print(f"[codebase-scorecard] Fetch warning: {exc}", file=sys.stderr)
        if soft_fail:
            print("[codebase-scorecard] Preserving existing validated SVG (--soft-fail).", file=sys.stderr)
            return 0
        return 1

    running_in_actions = os.environ.get("GITHUB_ACTIONS", "") == "true"
    has_private_token = bool(os.environ.get("PROFILE_STATS_TOKEN", "").strip())
    if running_in_actions and not has_private_token and not allow_public_only and auth_scope == "PUBLIC ONLY":
        print("[codebase-scorecard] Preserving private-inclusive SVG baseline (no PROFILE_STATS_TOKEN in Actions).")
        return 0

    metrics = aggregate_codebase_metrics(analyses, auth_scope)
    svg = render_codebase_scorecard_svg(metrics)
    ga.validate_svg_safe(svg, forbidden_tokens=(token,))

    if dry_run:
        print(
            f"[codebase-scorecard] Dry run OK: scope={auth_scope} | repos={metrics['total_scanned']} | "
            f"logic={metrics['logic']['pct']}% | sec={metrics['security']['pct']}% | "
            f"arch={metrics['architecture']['pct']}% | uiux={metrics['uiux']['pct']}%"
        )
        return 0

    target = assets_dir / "analytics-codebase.svg"
    updated = ga.atomic_write_text(target, svg)
    print(
        f"[codebase-scorecard] scope={auth_scope} | repos={metrics['total_scanned']} | "
        f"updated={updated} ({target.stat().st_size} B)"
    )
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Codebase Engineering Evidence Scorecard SVG.")
    parser.add_argument("--soft-fail", action="store_true", help="Exit 0 and preserve existing SVG if API fails.")
    parser.add_argument("--allow-public-only", action="store_true", help="Allow overwriting private-inclusive SVG with public-only data.")
    parser.add_argument("--dry-run", action="store_true", help="Scan and validate SVG without writing file.")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    sys.exit(
        run_scorecard(
            soft_fail=args.soft_fail,
            allow_public_only=args.allow_public_only,
            dry_run=args.dry_run,
        )
    )
