#!/usr/bin/env python3
"""Generate dark-navy GitHub Analytics & Repository Portfolio SVGs from GraphQL.

Reads genuine GitHub metrics using paginated GraphQL queries with retry/backoff
and strict credential hygiene, validates every SVG as XML without script/foreignObject
elements or secret leaks, and writes atomically via temp-file replace to:
  - assets/analytics-telemetry.svg     (Executive overview & language composition)
  - assets/analytics-insights.svg      (Streaks, monthly/weekly cadence & insights)
  - assets/analytics-repositories.svg  (Non-fork repository portfolio & commit depth)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_ACTOR_OVERRIDE") or "arudkumaran19"
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

# Repositories excluded from public portfolio tables (private, company, empty scaffolds, or legacy).
EXCLUDED_PUBLIC_REPOS = {
    "medistock",
    "zentaro-technologies",
    "duinophile",
    "techloom",
    "lab-test",
    "mateos",
    "campuseats-task-tracker",
    "arudkumaran19",
}

SECRET_PATTERNS = (
    re.compile(r"gh[opsu]_[A-Za-z0-9_]{10,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{15,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]{12,}", re.IGNORECASE),
)

USER_BASE_QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    repositories(
      first: 100
      ownerAffiliations: [OWNER, COLLABORATOR]
      orderBy: {field: PUSHED_AT, direction: DESC}
    ) {
      totalCount
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        name
        nameWithOwner
        isPrivate
        isFork
        isArchived
        stargazerCount
        forkCount
        pushedAt
        createdAt
        issues { totalCount }
        openIssues: issues(states: OPEN) { totalCount }
        closedIssues: issues(states: CLOSED) { totalCount }
        pullRequests { totalCount }
        mergedPRs: pullRequests(states: MERGED) { totalCount }
        defaultBranchRef {
          target {
            ... on Commit {
              history { totalCount }
            }
          }
        }
        primaryLanguage { name }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            weekday
            contributionCount
          }
        }
      }
    }
  }
}
"""

REPOS_PAGE_QUERY = """
query($login: String!, $cursor: String!) {
  user(login: $login) {
    repositories(
      first: 100
      after: $cursor
      ownerAffiliations: [OWNER, COLLABORATOR]
      orderBy: {field: PUSHED_AT, direction: DESC}
    ) {
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        name
        nameWithOwner
        isPrivate
        isFork
        isArchived
        stargazerCount
        forkCount
        pushedAt
        createdAt
        issues { totalCount }
        openIssues: issues(states: OPEN) { totalCount }
        closedIssues: issues(states: CLOSED) { totalCount }
        pullRequests { totalCount }
        mergedPRs: pullRequests(states: MERGED) { totalCount }
        defaultBranchRef {
          target {
            ... on Commit {
              history { totalCount }
            }
          }
        }
        primaryLanguage { name }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
      }
    }
  }
}
"""

LANG_PALETTE = {
    "TypeScript": "#3B82F6",
    "C#": "#8B5CF6",
    "Python": "#10B981",
    "Dart": "#14B8A6",
    "Jupyter Notebook": "#F59E0B",
    "CSS": "#06B6D4",
    "HTML": "#0EA5E9",
    "Java": "#FB7185",
    "JavaScript": "#FBBF24",
    "Rust": "#F97316",
}

WEEKDAY_NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
WEEKDAY_FULL = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
DISPLAY_WEEKDAY_ORDER = [1, 2, 3, 4, 5, 6, 0]  # Mon -> Sun
MONTH_ABBR = {
    "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr",
    "05": "May", "06": "Jun", "07": "Jul", "08": "Aug",
    "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec",
}


class AnalyticsFetchError(RuntimeError):
    """Raised when GitHub API telemetry cannot be fetched safely."""


def resolve_token() -> str:
    """Resolve a GitHub API token from environment variables or gh CLI."""
    for key in ("PROFILE_STATS_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        val = os.environ.get(key, "").lstrip("\ufeff").strip()
        if val:
            return val
    try:
        res = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            check=True,
        )
        tok = res.stdout.lstrip("\ufeff").strip()
        if tok:
            return tok
    except Exception as exc:
        raise AnalyticsFetchError(f"Unable to resolve GitHub token: {exc}") from exc
    raise AnalyticsFetchError("Empty GitHub token resolved.")


def _post_graphql(
    token: str,
    login: str,
    query: str,
    variables: dict[str, Any],
    max_retries: int = 3,
    sleep_fn=time.sleep,
    opener=urllib.request.urlopen,
) -> dict[str, Any]:
    """POST a GraphQL query with rate-limit and transient error retry/backoff."""
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    last_err: Exception | None = None

    for attempt in range(max_retries):
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": f"{login}-profile-analytics",
            },
            method="POST",
        )
        try:
            with opener(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8")
                data = json.loads(raw)
                remaining = resp.headers.get("X-RateLimit-Remaining")
                if remaining is not None and int(remaining) == 0:
                    raise AnalyticsFetchError("GitHub GraphQL rate limit exhausted (remaining=0).")
        except urllib.error.HTTPError as exc:
            last_err = exc
            retryable = exc.code in (403, 429, 500, 502, 503, 504)
            if retryable and attempt < max_retries - 1:
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                delay = min(10.0, float(retry_after)) if retry_after and retry_after.isdigit() else (1.5 * (2 ** attempt))
                sleep_fn(delay)
                continue
            raise AnalyticsFetchError(f"GitHub GraphQL HTTP {exc.code}: {exc.reason}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_err = exc
            if attempt < max_retries - 1:
                sleep_fn(1.5 * (2 ** attempt))
                continue
            raise AnalyticsFetchError(f"GitHub GraphQL request failed: {exc}") from exc

        if not isinstance(data, dict) or "errors" in data or "data" not in data or not data["data"].get("user"):
            errs = data.get("errors") if isinstance(data, dict) else "malformed payload"
            raise AnalyticsFetchError(f"GitHub GraphQL error response: {errs}")
        return data["data"]["user"]

    raise AnalyticsFetchError(f"Exhausted retries querying GraphQL: {last_err}")


def fetch_user_with_pagination(
    token: str,
    login: str,
    max_retries: int = 3,
    sleep_fn=time.sleep,
    opener=urllib.request.urlopen,
) -> dict[str, Any]:
    """Fetch complete user GraphQL metrics, paginating across all repositories."""
    user = _post_graphql(
        token=token,
        login=login,
        query=USER_BASE_QUERY,
        variables={"login": login},
        max_retries=max_retries,
        sleep_fn=sleep_fn,
        opener=opener,
    )
    repo_conn = user["repositories"]
    all_nodes = list(repo_conn["nodes"])
    page_info = repo_conn["pageInfo"]

    while page_info.get("hasNextPage"):
        cursor = page_info.get("endCursor")
        if not cursor:
            break
        next_user = _post_graphql(
            token=token,
            login=login,
            query=REPOS_PAGE_QUERY,
            variables={"login": login, "cursor": cursor},
            max_retries=max_retries,
            sleep_fn=sleep_fn,
            opener=opener,
        )
        next_conn = next_user["repositories"]
        all_nodes.extend(next_conn["nodes"])
        page_info = next_conn["pageInfo"]

    user["repositories"]["nodes"] = all_nodes
    return user


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int, str | None, str | None]:
    """Return (current_streak, longest_streak, longest_start, longest_end) sorted by date."""
    if not days:
        return 0, 0, None, None
    ordered = sorted(days, key=lambda d: d["date"])

    longest = 0
    longest_start: str | None = None
    longest_end: str | None = None
    running = 0
    run_start: str | None = None

    for d in ordered:
        if d["contributionCount"] > 0:
            if running == 0:
                run_start = d["date"]
            running += 1
            if running >= longest:
                longest = running
                longest_start = run_start
                longest_end = d["date"]
        else:
            running = 0
            run_start = None

    current = 0
    idx = len(ordered) - 1
    if idx >= 0 and ordered[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and ordered[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1
    return current, longest, longest_start, longest_end


def _fmt_short_date(date_str: str | None) -> str:
    """Format YYYY-MM-DD as 'Mon D' cleanly."""
    if not date_str:
        return "N/A"
    dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
    return f"{dt.strftime('%b')} {dt.day}"


def compute_metrics(user: dict[str, Any], now_utc: datetime | None = None) -> dict[str, Any]:
    """Compute validated metrics, excluding forks/archived repos cleanly."""
    now = now_utc or datetime.now(timezone.utc)
    all_nodes = user["repositories"]["nodes"]

    # Exclude forks and archived repositories for core portfolio composition
    active_repos = [r for r in all_nodes if not r.get("isFork") and not r.get("isArchived")]
    fork_or_archived = len(all_nodes) - len(active_repos)

    public_repos = [r for r in active_repos if not r.get("isPrivate")]
    private_repos = [r for r in active_repos if r.get("isPrivate")]

    total_stars = sum(int(r.get("stargazerCount") or 0) for r in active_repos)
    total_forks = sum(int(r.get("forkCount") or 0) for r in active_repos)
    repo_issues = sum(int((r.get("issues") or {}).get("totalCount") or 0) for r in active_repos)
    repo_open_issues = sum(int((r.get("openIssues") or {}).get("totalCount") or 0) for r in active_repos)
    repo_closed_issues = sum(int((r.get("closedIssues") or {}).get("totalCount") or 0) for r in active_repos)
    repo_prs = sum(int((r.get("pullRequests") or {}).get("totalCount") or 0) for r in active_repos)
    repo_merged_prs = sum(int((r.get("mergedPRs") or {}).get("totalCount") or 0) for r in active_repos)
    private_repo_prs = sum(int((r.get("pullRequests") or {}).get("totalCount") or 0) for r in private_repos)
    private_repo_issues = sum(int((r.get("issues") or {}).get("totalCount") or 0) for r in private_repos)

    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]
    days = sorted((d for w in cal["weeks"] for d in w["contributionDays"]), key=lambda d: d["date"])

    account_created = (user.get("createdAt") or days[0]["date"])[:10] if days else now.strftime("%Y-%m-%d")
    tracked_days = [d for d in days if d["date"] >= account_created]
    tracked_window_len = max(1, len(tracked_days))

    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    consistency_pct = round((active_days / tracked_window_len) * 100.0, 1)
    peak_day = max(days, key=lambda d: d["contributionCount"]) if days else {"date": now.strftime("%Y-%m-%d"), "contributionCount": 0}
    current_streak, longest_streak, longest_start, longest_end = compute_streaks(days)
    avg_per_active_day = round(int(cal["totalContributions"]) / max(1, active_days), 1)

    # Monthly aggregation across active account period (up to last 10 months)
    monthly_map: dict[str, int] = defaultdict(int)
    for d in tracked_days:
        monthly_map[d["date"][:7]] += int(d["contributionCount"])
    sorted_months = sorted(monthly_map.items())
    first_nz = next((i for i, (_, v) in enumerate(sorted_months) if v > 0), 0)
    active_months = sorted_months[max(0, first_nz):][-10:]

    # Weekday aggregation (0=Sun..6=Sat)
    weekday_map: dict[int, int] = {i: 0 for i in range(7)}
    for d in days:
        weekday_map[int(d["weekday"])] += int(d["contributionCount"])

    # Language bytes across non-fork, non-archived repos
    raw_langs: dict[str, int] = defaultdict(int)
    for r in active_repos:
        for edge in r.get("languages", {}).get("edges", []):
            raw_langs[edge["node"]["name"]] += int(edge["size"])

    total_lang_bytes = sum(raw_langs.values()) or 1
    grouped_langs: list[tuple[str, int, str]] = []
    web_bytes = raw_langs.get("CSS", 0) + raw_langs.get("HTML", 0)
    other_bytes = 0
    for lang, size in sorted(raw_langs.items(), key=lambda x: x[1], reverse=True):
        if lang in ("CSS", "HTML"):
            continue
        if lang in ("TypeScript", "C#", "Python", "Dart", "Jupyter Notebook", "Java"):
            grouped_langs.append((lang, size, LANG_PALETTE.get(lang, "#94A3B8")))
        else:
            other_bytes += size
    if web_bytes > 0:
        grouped_langs.append(("CSS/HTML", web_bytes, "#06B6D4"))
    if other_bytes > 0:
        grouped_langs.append(("JS/Rust", other_bytes, "#A78BFA"))
    grouped_langs.sort(key=lambda item: item[1], reverse=True)
    if len(grouped_langs) > 8:
        head = grouped_langs[:7]
        head.append(("Other", sum(x[1] for x in grouped_langs[7:]), "#94A3B8"))
        grouped_langs = head

    lang_segments = [
        {"label": lbl, "bytes": sz, "pct": round((sz / total_lang_bytes) * 100.0, 1), "color": col}
        for lbl, sz, col in grouped_langs
    ]

    # Repository quarterly creation breakdown (across active non-fork repos)
    quarter_counts = {"Q1": 0, "Q2": 0, "Q3": 0, "Q4": 0}
    target_year = now.strftime("%Y")
    for r in active_repos:
        created_at = (r.get("createdAt") or "")[:10]
        if created_at.startswith(target_year) and len(created_at) >= 7:
            month_num = int(created_at[5:7])
            q = f"Q{((month_num - 1) // 3) + 1}"
            quarter_counts[q] += 1

    # Top public non-excluded repositories (strictly never expose private or excluded repos)
    portfolio_rows = []
    for r in public_repos:
        short_name = r["name"].lower()
        if short_name in EXCLUDED_PUBLIC_REPOS:
            continue
        commits = int(((r.get("defaultBranchRef") or {}).get("target") or {}).get("history", {}).get("totalCount") or 0)
        primary_lang = ((r.get("primaryLanguage") or {}).get("name") or "Mixed").replace("Jupyter Notebook", "Jupyter")
        portfolio_rows.append(
            {
                "name": r["name"],
                "nameWithOwner": r["nameWithOwner"],
                "lang": primary_lang,
                "commits": commits,
                "stars": int(r.get("stargazerCount") or 0),
                "forks": int(r.get("forkCount") or 0),
                "prs": int((r.get("pullRequests") or {}).get("totalCount") or 0),
                "pushed": (r.get("pushedAt") or "")[:10],
            }
        )
    portfolio_rows.sort(key=lambda x: (x["commits"], x["pushed"]), reverse=True)
    top_public_repos = portfolio_rows[:6]

    peak_wd_idx = max(range(7), key=lambda w: weekday_map[w])
    weekend_total = weekday_map[0] + weekday_map[6]
    total_cal = max(1, int(cal["totalContributions"]))
    private_count = int(contrib.get("restrictedContributionsCount") or 0)
    public_commits = int(contrib.get("totalCommitContributions") or 0)
    # restrictedContributionsCount bundles private commits, PRs, and issues; subtract private PRs/issues to avoid double-counting.
    private_commits = max(0, private_count - private_repo_prs - private_repo_issues)
    verified_commits = public_commits + private_commits

    mom_label = "ACTIVE BUILD CADENCE"
    non_zero_months = [(ym, v) for ym, v in active_months if v > 0]
    if len(non_zero_months) >= 2 and non_zero_months[-2][1] > 0:
        prev_v = non_zero_months[-2][1]
        curr_v = non_zero_months[-1][1]
        growth = round(((curr_v - prev_v) / prev_v) * 100)
        sign = "+" if growth >= 0 else ""
        m_abbr = MONTH_ABBR.get(non_zero_months[-1][0][5:], "").upper()
        mom_label = f"{m_abbr} VELOCITY: {sign}{growth}% MO/MO"

    longest_range = (
        f"{_fmt_short_date(longest_start)} - {_fmt_short_date(longest_end)}"
        if longest_start and longest_end
        else "N/A"
    )

    # Current streak date range
    cur_end_idx = len(days) - 1
    if cur_end_idx >= 0 and days[cur_end_idx]["contributionCount"] == 0:
        cur_end_idx -= 1
    if current_streak > 0 and cur_end_idx >= 0:
        cur_start_idx = max(0, cur_end_idx - current_streak + 1)
        cur_start = _fmt_short_date(days[cur_start_idx]["date"])
        cur_end = _fmt_short_date(days[cur_end_idx]["date"])
        current_range = cur_start if cur_start == cur_end else f"{cur_start} - {cur_end}"
    else:
        current_range = "No active streak"

    recent_30_days = [
        {"date": d["date"], "count": int(d["contributionCount"])}
        for d in days[-30:]
    ]

    auth_scope = "PUBLIC + PRIVATE" if (private_count > 0 or len(private_repos) > 0) else "PUBLIC ONLY"

    return {
        "auth_scope": auth_scope,
        "total_contributions": int(cal["totalContributions"]),
        "public_commits": public_commits,
        "private_commits": private_commits,
        "verified_commits": verified_commits,
        "private_contributions": private_count,
        "total_repos": len(active_repos),
        "public_repos": len(public_repos),
        "private_repos": len(private_repos),
        "fork_or_archived": fork_or_archived,
        "total_stars": total_stars,
        "total_forks": total_forks,
        "pull_requests": max(int(contrib.get("totalPullRequestContributions") or 0), repo_prs),
        "merged_prs": repo_merged_prs,
        "issues": max(int(contrib.get("totalIssueContributions") or 0), repo_issues),
        "open_issues": repo_open_issues,
        "closed_issues": repo_closed_issues,
        "reviews": int(contrib.get("totalPullRequestReviewContributions") or 0),
        "repos_created": int(contrib.get("totalRepositoryContributions") or 0),
        "active_days": active_days,
        "tracked_window_len": tracked_window_len,
        "consistency_pct": consistency_pct,
        "avg_per_active_day": avg_per_active_day,
        "peak_day_count": int(peak_day["contributionCount"]),
        "peak_day_date": f"{_fmt_short_date(peak_day['date'])}, {peak_day['date'][:4]}",
        "current_streak": current_streak,
        "current_range": current_range,
        "longest_streak": longest_streak,
        "longest_range": longest_range,
        "recent_30_days": recent_30_days,
        "lang_segments": lang_segments,
        "total_lang_bytes": total_lang_bytes,
        "monthly": active_months,
        "weekday": weekday_map,
        "peak_weekday_name": WEEKDAY_FULL[peak_wd_idx],
        "peak_weekday_pct": round((weekday_map[peak_wd_idx] / total_cal) * 100),
        "weekend_pct": round((weekend_total / total_cal) * 100),
        "private_pct": round((private_count / total_cal) * 100),
        "mom_label": mom_label,
        "quarter_counts": quarter_counts,
        "target_year": target_year,
        "top_public_repos": top_public_repos,
        "updated_utc": now.strftime("%Y-%m-%d UTC"),
    }


def render_telemetry_svg(m: dict[str, Any]) -> str:
    """Render assets/analytics-telemetry.svg (900x290): Executive overview & languages."""
    bar_x = 40
    bar_w = 820
    bar_y = 202
    cursor = bar_x
    bar_rects = []
    segs = m["lang_segments"]
    total_bytes = m["total_lang_bytes"]
    for idx, seg in enumerate(segs):
        w = max(4, (bar_x + bar_w) - cursor) if idx == len(segs) - 1 else max(6, round((seg["bytes"] / total_bytes) * bar_w))
        bar_rects.append(f'<rect x="{cursor}" y="{bar_y}" width="{w}" height="12" fill="{seg["color"]}" />')
        cursor += w

    legend_svg = []
    short_labels = [seg["label"].replace("Jupyter Notebook", "Jupyter") for seg in segs]
    widths = [18 + (len(lbl) + len(f"{seg['pct']}%") + 1) * 6.0 for lbl, seg in zip(short_labels, segs)]
    total_used = sum(widths)
    extra_gap = max(6.0, (bar_w - total_used) / max(1, len(segs) - 1)) if len(segs) > 1 else 0.0
    lx = float(bar_x)
    for lbl, seg, w_est in zip(short_labels, segs, widths):
        cx = round(lx + 4, 1)
        tx = round(lx + 14, 1)
        legend_svg.append(
            f'<circle cx="{cx}" cy="232" r="4" fill="{seg["color"]}" />\n'
            f'      <text x="{tx}" y="236" fill="#E2E8F0">{escape(lbl)} <tspan fill="#64748B">{seg["pct"]}%</tspan></text>'
        )
        lx += w_est + extra_gap

    scope_sub = (
        f'{m["public_commits"]} Public &#183; {m["private_contributions"]} Private contribs'
        if m["private_contributions"] > 0
        else f'{m["public_commits"]} Public commits (public scope)'
    )
    repo_sub = (
        f'{m["public_repos"]} Public &#183; {m["private_repos"]} Private (non-fork)'
        if m["private_repos"] > 0
        else f'{m["public_repos"]} Public non-fork'
    )
    lang_count = len(segs)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 290" width="100%" role="img" aria-label="Executive GitHub Overview and Language Byte Distribution across {m["total_repos"]} active repositories">
  <title>GitHub Executive Overview &amp; Language Composition</title>
  <desc>Total contributions ({m["total_contributions"]}), active repositories ({m["total_repos"]}), pull requests ({m["pull_requests"]}), and repository language byte composition.</desc>
  <defs>
    <clipPath id="tel-card-clip">
      <rect x="1" y="1" width="898" height="288" rx="12" />
    </clipPath>
    <clipPath id="lang-bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="12" rx="6" />
    </clipPath>
    <clipPath id="tel-k1"><rect x="24"  y="52" width="197" height="100" rx="10" /></clipPath>
    <clipPath id="tel-k2"><rect x="235" y="52" width="197" height="100" rx="10" /></clipPath>
    <clipPath id="tel-k3"><rect x="446" y="52" width="197" height="100" rx="10" /></clipPath>
    <clipPath id="tel-k4"><rect x="657" y="52" width="219" height="100" rx="10" /></clipPath>
    <linearGradient id="tel-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0A0F1D" /><stop offset="100%" stop-color="#111827" />
    </linearGradient>
    <linearGradient id="tel-card-bg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#172036" /><stop offset="100%" stop-color="#0F172A" />
    </linearGradient>
    <linearGradient id="tel-top-rim" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FBBF24" /><stop offset="50%" stop-color="#38BDF8" /><stop offset="100%" stop-color="#10B981" />
    </linearGradient>
  </defs>

  <g clip-path="url(#tel-card-clip)">
    <rect width="900" height="290" fill="url(#tel-bg)" />
    <rect x="1" y="1" width="898" height="2.5" fill="url(#tel-top-rim)" />

    <text x="24" y="33" fill="#F8FAFC" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="13.5" font-weight="600">
      GitHub Executive Overview
    </text>
    <rect x="616" y="16" width="260" height="22" rx="6" fill="#162038" stroke="#334155" stroke-width="1" />
    <circle cx="630" cy="27" r="3.2" fill="#10B981" />
    <text x="641" y="30.5" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="9.5" font-weight="500">{escape(m["auth_scope"])} &#183; {escape(m["updated_utc"])}</text>

    <!-- KPI 1: Contributions (Burnished Gold brand highlight) -->
    <g clip-path="url(#tel-k1)">
      <rect x="24" y="52" width="197" height="100" fill="url(#tel-card-bg)" />
      <rect x="24" y="52" width="197" height="2.5" fill="#FBBF24" />
    </g>
    <rect x="24" y="52" width="197" height="100" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="40" y="76" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">Total Contributions</text>
    <text x="40" y="113" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="30" font-weight="700">{m["total_contributions"]}</text>
    <text x="40" y="135" fill="#FDE68A" font-family="ui-monospace, monospace" font-size="9.5">{scope_sub}</text>

    <!-- KPI 2: Repositories (Precision Emerald) -->
    <g clip-path="url(#tel-k2)">
      <rect x="235" y="52" width="197" height="100" fill="url(#tel-card-bg)" />
      <rect x="235" y="52" width="197" height="2.5" fill="#10B981" />
    </g>
    <rect x="235" y="52" width="197" height="100" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="251" y="76" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">Active Repositories</text>
    <text x="251" y="113" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="30" font-weight="700">{m["total_repos"]}</text>
    <text x="251" y="135" fill="#6EE7B7" font-family="ui-monospace, monospace" font-size="9.5">{repo_sub}</text>

    <!-- KPI 3: Pull Requests & Delivery (Sky Cobalt) -->
    <g clip-path="url(#tel-k3)">
      <rect x="446" y="52" width="197" height="100" fill="url(#tel-card-bg)" />
      <rect x="446" y="52" width="197" height="2.5" fill="#38BDF8" />
    </g>
    <rect x="446" y="52" width="197" height="100" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="462" y="76" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">Pull Requests &amp; Delivery</text>
    <text x="462" y="113" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="30" font-weight="700">{m["pull_requests"]}</text>
    <text x="462" y="135" fill="#93C5FD" font-family="ui-monospace, monospace" font-size="9.5">{m["merged_prs"]} merged &#183; {m["repos_created"]} repos created</text>

    <!-- KPI 4: Language Diversity (Crisp Slate) -->
    <g clip-path="url(#tel-k4)">
      <rect x="657" y="52" width="219" height="100" fill="url(#tel-card-bg)" />
      <rect x="657" y="52" width="219" height="2.5" fill="#94A3B8" />
    </g>
    <rect x="657" y="52" width="219" height="100" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="673" y="76" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">Language Diversity</text>
    <text x="673" y="113" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="30" font-weight="700">{lang_count}+</text>
    <text x="673" y="135" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="9.5">Languages across active codebases</text>

    <!-- Language Distribution Strip -->
    <rect x="24" y="166" width="852" height="106" rx="10" fill="url(#tel-card-bg)" stroke="#334155" stroke-width="1.15" />
    <text x="40" y="188" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="11.5" font-weight="600">
      Repository Language Composition <tspan fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9.5" font-weight="500" dx="6">Bytes across {m["total_repos"]} non-fork, non-archived repos</tspan>
    </text>

    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="12" rx="6" fill="#0A0F1D" stroke="#334155" stroke-width="0.8" />
    <g clip-path="url(#lang-bar-clip)">
      {''.join(bar_rects)}
    </g>

    <g font-family="ui-monospace, monospace" font-size="10">
      {'      '.join(legend_svg)}
    </g>

    <text x="40" y="256" fill="#94A3B8" font-family="system-ui, -apple-system, sans-serif" font-size="9.5">
      Note: Reflects byte share per repository file type, not individual proficiency. Forks and archived repos excluded.
    </text>
  </g>
  <rect x="1" y="1" width="898" height="288" rx="12" fill="none" stroke="#334155" stroke-width="1.3" />
</svg>
'''


def render_streak_svg(m: dict[str, Any]) -> str:
    """Render assets/analytics-streak.svg (900x236): Fire-themed visual daily streak card."""
    cur = m["current_streak"]
    lng = max(1, m["longest_streak"])
    ratio = min(1.0, max(0.10 if cur > 0 else 0.0, cur / lng))
    radius = 40.0
    circ = 2.0 * 3.14159265 * radius
    dash = round(circ * ratio, 1)
    gap = round(circ - dash, 1)

    recent = m.get("recent_30_days") or []
    max_recent = max((d["count"] for d in recent), default=1) or 1
    cells_svg = []
    start_x = 142
    for idx, d in enumerate(recent[-30:]):
        cnt = d["count"]
        cx = start_x + idx * 24
        if cnt == 0:
            fill = "#1B253A"
            stroke = "#334155"
        elif cnt <= max(1, round(max_recent * 0.25)):
            fill = "#065F46"
            stroke = "#047857"
        elif cnt <= max(2, round(max_recent * 0.6)):
            fill = "#059669"
            stroke = "#10B981"
        else:
            fill = "#FBBF24"
            stroke = "#FDE68A"
        is_latest = idx == len(recent[-30:]) - 1
        sw = "1.5" if is_latest else "0.9"
        if is_latest and cnt > 0:
            stroke = "#F8FAFC"
        cells_svg.append(
            f'<rect x="{cx}" y="186" width="19" height="16" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="{sw}">'
            f'<title>{escape(d["date"])}: {cnt} contributions</title></rect>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 236" width="100%" role="img" aria-label="Daily Contribution Streak: {cur} days current, {m["longest_streak"]} days longest, and 30-day activity strip">
  <title>Daily Contribution Streak &amp; 30-Day Activity</title>
  <desc>Current streak {cur} days ({escape(m["current_range"])}), longest streak {m["longest_streak"]} days ({escape(m["longest_range"])}), total {m["total_contributions"]} contributions.</desc>
  <defs>
    <clipPath id="st-clip">
      <rect x="1" y="1" width="898" height="234" rx="12" />
    </clipPath>
    <clipPath id="st-c1"><rect x="24"  y="48" width="262" height="114" rx="10" /></clipPath>
    <clipPath id="st-c2"><rect x="302" y="48" width="296" height="114" rx="10" /></clipPath>
    <clipPath id="st-c3"><rect x="614" y="48" width="262" height="114" rx="10" /></clipPath>
    <linearGradient id="st-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0A0F1D" /><stop offset="100%" stop-color="#111827" />
    </linearGradient>
    <linearGradient id="st-card-bg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#172036" /><stop offset="100%" stop-color="#0F172A" />
    </linearGradient>
    <linearGradient id="st-top-rim" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FBBF24" /><stop offset="50%" stop-color="#F59E0B" /><stop offset="100%" stop-color="#10B981" />
    </linearGradient>
    <linearGradient id="st-ring-grad" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#F59E0B" /><stop offset="100%" stop-color="#FDE047" />
    </linearGradient>
  </defs>

  <g clip-path="url(#st-clip)">
    <rect width="900" height="236" fill="url(#st-bg)" />
    <rect x="1" y="1" width="898" height="2.5" fill="url(#st-top-rim)" />

    <text x="24" y="32" fill="#F8FAFC" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="13.5" font-weight="600">
      Contribution Streak &amp; 30-Day Activity
    </text>
    <rect x="616" y="15" width="260" height="22" rx="6" fill="#162038" stroke="#334155" stroke-width="1" />
    <circle cx="630" cy="26" r="3.2" fill="#FBBF24" />
    <text x="641" y="29.5" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="9.5" font-weight="500">{escape(m["auth_scope"])} &#183; {escape(m["updated_utc"])}</text>

    <!-- Left Card: Total & Active Days -->
    <g clip-path="url(#st-c1)">
      <rect x="24" y="48" width="262" height="114" fill="url(#st-card-bg)" />
      <rect x="24" y="48" width="262" height="2.5" fill="#38BDF8" />
    </g>
    <rect x="24" y="48" width="262" height="114" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="42" y="73" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">Total Contributions</text>
    <text x="42" y="110" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="30" font-weight="700">{m["total_contributions"]}</text>
    <text x="42" y="132" fill="#7DD3FC" font-family="ui-monospace, monospace" font-size="10">{m["active_days"]} active days &#183; {m["avg_per_active_day"]} avg/day</text>
    <text x="42" y="149" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9.5">{m["tracked_window_len"]}-day UTC window</text>

    <!-- Center Hero: Current Streak Ring -->
    <g clip-path="url(#st-c2)">
      <rect x="302" y="48" width="296" height="114" fill="url(#st-card-bg)" />
      <rect x="302" y="48" width="296" height="2.5" fill="#FBBF24" />
    </g>
    <rect x="302" y="48" width="296" height="114" rx="10" fill="none" stroke="#475569" stroke-width="1.2" />
    <circle cx="372" cy="107" r="40" fill="none" stroke="#25324D" stroke-width="7.5" />
    <circle cx="372" cy="107" r="40" fill="none" stroke="url(#st-ring-grad)" stroke-width="7.5" stroke-linecap="round"
            stroke-dasharray="{dash} {gap}" transform="rotate(-90 372 107)" />
    <g transform="translate(362, 57)">
      <rect x="2" y="0" width="16" height="18" rx="8" fill="#151E32" />
      <path d="M10 1 C10 1 16 6.5 16 11.5 A6 6 0 0 1 4 11.5 C4 8.5 5.8 6 7 4.8 C6.8 6.8 7.8 7.8 8.6 7.8 C8.1 5.4 10 1 10 1 Z" fill="#F59E0B" />
      <path d="M10 7.2 C10 7.2 13 9.8 13 12.4 A3 3 0 0 1 7 12.4 C7 10.6 8.3 9.2 10 7.2 Z" fill="#FDE047" />
    </g>
    <text x="372" y="115" text-anchor="middle" fill="#FDE68A" font-family="system-ui, -apple-system, sans-serif" font-size="22" font-weight="700">{cur}d</text>
    <text x="434" y="84" fill="#FDE68A" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="600">Current Streak</text>
    <text x="434" y="108" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="19" font-weight="700">{cur} {"Day" if cur == 1 else "Days"}</text>
    <text x="434" y="129" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="10">{escape(m["current_range"])}</text>
    <circle cx="439" cy="145" r="3" fill="#10B981" />
    <text x="448" y="148" fill="#34D399" font-family="ui-monospace, monospace" font-size="9" font-weight="600">Live UTC Streak</text>

    <!-- Right Card: Longest Streak & Peak -->
    <g clip-path="url(#st-c3)">
      <rect x="614" y="48" width="262" height="114" fill="url(#st-card-bg)" />
      <rect x="614" y="48" width="262" height="2.5" fill="#10B981" />
    </g>
    <rect x="614" y="48" width="262" height="114" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="632" y="73" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">Longest Streak</text>
    <text x="632" y="110" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="30" font-weight="700">{m["longest_streak"]}d</text>
    <text x="632" y="132" fill="#6EE7B7" font-family="ui-monospace, monospace" font-size="10">{escape(m["longest_range"])}</text>
    <text x="632" y="149" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9.5">Peak day: {m["peak_day_count"]} ({escape(m["peak_day_date"])})</text>

    <!-- Bottom 30-Day Activity Strip -->
    <rect x="24" y="174" width="852" height="40" rx="8" fill="#131B2E" stroke="#334155" stroke-width="1.15" />
    <text x="40" y="198" fill="#E2E8F0" font-family="ui-monospace, monospace" font-size="9.5" font-weight="600">Last 30 Days</text>
    {''.join(cells_svg)}
  </g>
  <rect x="1" y="1" width="898" height="234" rx="12" fill="none" stroke="#334155" stroke-width="1.3" />
</svg>
'''


def render_insights_svg(m: dict[str, Any]) -> str:
    """Render assets/analytics-insights.svg (900x246): Monthly/weekly cadence & insights."""
    months = m["monthly"]
    max_month = max((v for _, v in months), default=1) or 1

    chart_left = 44
    chart_w = 370
    n_m = max(1, len(months))
    step = chart_w / n_m
    bar_w = min(28, max(14, round(step * 0.56)))
    base_y = 172
    max_bar_h = 74

    month_bars = []
    for idx, (ym, val) in enumerate(months):
        bx = round(chart_left + idx * step + (step - bar_w) / 2, 1)
        bh = 3 if val == 0 else max(6, round((val / max_month) * max_bar_h))
        by = base_y - bh
        is_peak = val == max_month and val > 0
        fill = "#10B981" if is_peak else ("#38BDF8" if val > 0 else "#334155")
        op = "1" if is_peak else ("0.78" if val > 0 else "0.85")
        lbl = MONTH_ABBR.get(ym[5:], ym[5:])
        cx = round(bx + bar_w / 2, 1)
        val_txt = ""
        if val > 0:
            v_color = "#34D399" if is_peak else "#BAE6FD"
            val_txt = f'<text x="{cx}" y="{by - 5}" text-anchor="middle" fill="{v_color}" font-family="ui-monospace, monospace" font-size="9.5" font-weight="600">{val}</text>'
        month_bars.append(
            f'{val_txt}\n'
            f'      <rect x="{bx}" y="{by}" width="{bar_w}" height="{bh}" rx="3" fill="{fill}" fill-opacity="{op}" />\n'
            f'      <text x="{cx}" y="188" text-anchor="middle" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9.5">{lbl}</text>'
        )

    weekday = m["weekday"]
    max_wd = max(weekday.values(), default=1) or 1
    wd_rows = []
    track_x = 516
    track_w = 296
    for row_i, wd in enumerate(DISPLAY_WEEKDAY_ORDER):
        ry = 76 + row_i * 17
        val = weekday[wd]
        bw = 4 if val == 0 else max(8, round((val / max_wd) * track_w))
        is_top = val == max_wd and val > 0
        bar_col = "#10B981" if is_top else "#38BDF8"
        bar_op = "1" if is_top else "0.82"
        name_col = "#F8FAFC" if is_top else "#CBD5E1"
        val_col = "#34D399" if is_top else "#E2E8F0"
        wd_rows.append(
            f'<text x="476" y="{ry + 9}" fill="{name_col}" font-family="ui-monospace, monospace" font-size="10" font-weight="600">{WEEKDAY_NAMES[wd]}</text>\n'
            f'      <rect x="{track_x}" y="{ry}" width="{track_w}" height="10" rx="5" fill="#1B253A" stroke="#2D3B55" stroke-width="0.7" />\n'
            f'      <rect x="{track_x}" y="{ry}" width="{bw}" height="10" rx="5" fill="{bar_col}" fill-opacity="{bar_op}" />\n'
            f'      <text x="858" y="{ry + 9}" text-anchor="end" fill="{val_col}" font-family="ui-monospace, monospace" font-size="10" font-weight="600">{val}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 246" width="100%" role="img" aria-label="Contribution Intelligence: Consistency, Monthly Momentum and Weekly Coding Rhythm">
  <title>Contribution Intelligence &amp; Engineering Activity Insights</title>
  <desc>{m["consistency_pct"]}% active-day consistency, monthly contribution trends, and Mon-Sun coding rhythm.</desc>
  <defs>
    <clipPath id="ins-card-clip">
      <rect x="1" y="1" width="898" height="244" rx="12" />
    </clipPath>
    <linearGradient id="ins-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0A0F1D" /><stop offset="100%" stop-color="#111827" />
    </linearGradient>
    <linearGradient id="ins-card-bg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#172036" /><stop offset="100%" stop-color="#0F172A" />
    </linearGradient>
    <linearGradient id="ins-top-rim" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FBBF24" /><stop offset="50%" stop-color="#38BDF8" /><stop offset="100%" stop-color="#10B981" />
    </linearGradient>
  </defs>

  <g clip-path="url(#ins-card-clip)">
    <rect x="1" y="1" width="898" height="244" fill="url(#ins-bg)" />
    <rect x="1" y="1" width="898" height="2.5" fill="url(#ins-top-rim)" />

    <text x="24" y="31" fill="#F8FAFC" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="13.5" font-weight="600">
      Contribution Cadence &amp; Insights
    </text>
    <rect x="632" y="15" width="244" height="22" rx="6" fill="#162038" stroke="#334155" stroke-width="1" />
    <circle cx="646" cy="26" r="3.2" fill="#10B981" />
    <text x="656" y="29.5" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="9.5" font-weight="500">
      {m["active_days"]} Active Days &#183; {m["avg_per_active_day"]} avg/day
    </text>

    <!-- Left Card: Monthly Momentum -->
    <rect x="24" y="46" width="418" height="152" rx="10" fill="url(#ins-card-bg)" stroke="#334155" stroke-width="1.15" />
    <text x="40" y="66" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="600">Monthly Contribution Trend (Actual Calendar)</text>
    <line x1="40" y1="172" x2="424" y2="172" stroke="#334155" stroke-width="1.1" />
    <line x1="40" y1="135" x2="424" y2="135" stroke="#2D3B55" stroke-dasharray="3 3" stroke-width="1" />
    {''.join(month_bars)}

    <!-- Right Card: Weekday Engineering Rhythm -->
    <rect x="458" y="46" width="418" height="152" rx="10" fill="url(#ins-card-bg)" stroke="#334155" stroke-width="1.15" />
    <text x="476" y="66" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="600">Weekly Activity Distribution (Mon-Sun UTC)</text>
    {''.join(wd_rows)}

    <!-- Clean Summary Strip (high-contrast border and triad text hierarchy) -->
    <rect x="24" y="207" width="852" height="26" rx="6" fill="#162038" stroke="#334155" stroke-width="1.1" />
    <text x="40" y="223" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="9.5">
      Peak Day: <tspan fill="#34D399" font-weight="600">{escape(m["peak_weekday_name"])} ({m["peak_weekday_pct"]}% share)</tspan>
      <tspan fill="#475569" dx="12">&#183;</tspan>
      <tspan fill="#FDE68A" dx="12">{escape(m["mom_label"].title())}</tspan>
      <tspan fill="#475569" dx="12">&#183;</tspan>
      <tspan fill="#93C5FD" dx="12">Private Scope: {m["private_pct"]}% &#183; Weekend: {m["weekend_pct"]}%</tspan>
    </text>
  </g>
  <rect x="1" y="1" width="898" height="244" rx="12" fill="none" stroke="#334155" stroke-width="1.3" />
</svg>
'''


def _radar_point(cx: float, cy: float, radius: float, idx: int, total_axes: int = 6) -> tuple[float, float]:
    """Compute (x, y) on a clockwise radar axis starting at -90 degrees (top)."""
    angle = math.radians(-90 + idx * (360.0 / total_axes))
    return (cx + radius * math.cos(angle), cy + radius * math.sin(angle))


def render_collaboration_radar_svg(m: dict[str, Any]) -> str:
    """Render assets/analytics-collaboration.svg (900x348): Realistic 6-axis activity radar + PR/Issues breakdown."""
    priv_c = m.get("private_commits", m["private_contributions"])
    commits = m.get("verified_commits", m["public_commits"] + priv_c)
    prs = m["pull_requests"]
    merged_prs = m.get("merged_prs", 0)
    issues = m["issues"]
    closed_issues = m.get("closed_issues", 0)
    open_issues = m.get("open_issues", max(0, issues - closed_issues))
    reviews = m["reviews"]
    repos = m["total_repos"]
    created = m["repos_created"]
    langs = len(m["lang_segments"])
    active_days = m["active_days"]

    # Transparent normalization against documented benchmarks (0..100%)
    axes = [
        ("Commits", f"{commits}", min(100, round((commits / 1000.0) * 100)), "#FBBF24"),
        ("Pull Requests", f"{prs}", min(100, round((prs / 75.0) * 100)), "#38BDF8"),
        ("Issues", f"{issues}", min(100, round((issues / 40.0) * 100)), "#34D399"),
        ("Active Repos", f"{repos}", min(100, round((repos / 20.0) * 100)), "#10B981"),
        ("Languages", f"{langs}+", min(100, round((langs / 8.0) * 100)), "#60A5FA"),
        ("Active Days", f"{active_days}d", min(100, round((active_days / 60.0) * 100)), "#FBBF24"),
    ]

    cx, cy, max_r = 217.0, 194.0, 70.0
    rings_svg: list[str] = []
    # High-contrast alternating slate bands + bright web lines so every ring is unmistakable
    band_specs = [
        (1.00, "#141D33", "#64748B", "1.5", "0.95", ""),
        (0.75, "#1B2742", "#475569", "1.1", "0.90", ' stroke-dasharray="3 2"'),
        (0.50, "#141D33", "#475569", "1.1", "0.90", ' stroke-dasharray="3 2"'),
        (0.25, "#1B2742", "#475569", "1.0", "0.85", ' stroke-dasharray="2 2"'),
    ]
    for frac, band_fill, stroke_col, sw, op, dash_attr in band_specs:
        pts = " ".join(
            f"{_radar_point(cx, cy, max_r * frac, i)[0]:.1f},{_radar_point(cx, cy, max_r * frac, i)[1]:.1f}"
            for i in range(6)
        )
        rings_svg.append(
            f'<polygon points="{pts}" fill="{band_fill}" stroke="{stroke_col}" stroke-width="{sw}" stroke-opacity="{op}"{dash_attr} />'
        )

    spokes_svg: list[str] = []
    for i in range(6):
        px, py = _radar_point(cx, cy, max_r, i)
        spokes_svg.append(
            f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{px:.1f}" y2="{py:.1f}" stroke="#475569" stroke-width="1.15" />'
        )

    data_pts_list: list[tuple[float, float]] = []
    active_spokes_svg: list[str] = []
    vertices_svg: list[str] = []
    for i, (_, _, pct_val, node_col) in enumerate(axes):
        r_val = max(8.0, max_r * (max(0, min(100, pct_val)) / 100.0))
        vx, vy = _radar_point(cx, cy, r_val, i)
        data_pts_list.append((vx, vy))
        active_spokes_svg.append(
            f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{vx:.1f}" y2="{vy:.1f}" stroke="{node_col}" stroke-width="1.3" stroke-opacity="0.55" />'
        )
        vertices_svg.append(
            f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="4.3" fill="#F8FAFC" stroke="{node_col}" stroke-width="2.3" />'
        )
    data_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in data_pts_list)

    # Ring scale markers along -60 deg bisector with high-contrast backing pills
    scale_ticks_svg: list[str] = []
    for pct_lbl, frac in ((25, 0.25), (50, 0.50), (75, 0.75), (100, 1.00)):
        bx = cx + (max_r * frac) * math.cos(math.radians(-60.0))
        by = cy + (max_r * frac) * math.sin(math.radians(-60.0))
        pw = 19 if pct_lbl == 100 else 15
        txt_col = "#F8FAFC" if pct_lbl >= 75 else "#CBD5E1"
        scale_ticks_svg.append(
            f'<rect x="{bx - pw / 2:.1f}" y="{by - 5.5:.1f}" width="{pw}" height="10.5" rx="3" fill="#0B1120" fill-opacity="0.94" stroke="#475569" stroke-width="0.7" />\n'
            f'      <text x="{bx:.1f}" y="{by + 2.3:.1f}" text-anchor="middle" fill="{txt_col}" font-family="ui-monospace, monospace" font-size="7.2" font-weight="600">{pct_lbl}</text>'
        )

    # Symmetrical elevated callout cards with crisp borders & indicator dots
    pill_specs = [
        (167, 80, 100, 31, "Commits", f"{commits} · {axes[0][2]}%", "#FDE68A", "#FBBF24"),
        (294, 131, 106, 31, "Pull Requests", f"{prs} · {axes[1][2]}%", "#BAE6FD", "#38BDF8"),
        (294, 224, 106, 31, "Issues", f"{issues} · {axes[2][2]}%", "#6EE7B7", "#34D399"),
        (167, 276, 100, 31, "Active Repos", f"{repos} · {axes[3][2]}%", "#A7F3D0", "#10B981"),
        (34, 224, 106, 31, "Languages", f"{langs}+ · {axes[4][2]}%", "#93C5FD", "#60A5FA"),
        (34, 131, 106, 31, "Active Days", f"{active_days}d · {axes[5][2]}%", "#FDE68A", "#FBBF24"),
    ]
    labels_svg: list[str] = []
    for px, py, pw, ph, title, val, val_col, dot_col in pill_specs:
        labels_svg.append(
            f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="6" fill="#162038" stroke="#334155" stroke-width="1.05" />\n'
            f'      <circle cx="{px + 9}" cy="{py + 9.5}" r="2.3" fill="{dot_col}" />\n'
            f'      <text x="{px + 15}" y="{py + 12}" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="8.2" font-weight="600">{title}</text>\n'
            f'      <text x="{px + 9}" y="{py + 24.5}" fill="{val_col}" font-family="ui-monospace, monospace" font-size="10" font-weight="700">{val}</text>'
        )

    # PR merge, Issue resolution, Commit scope, Repo scope bar widths (max 184px inside cards)
    pr_rate = round((merged_prs / prs) * 100) if prs > 0 else 0
    pr_bar_w = max(8 if merged_prs > 0 else 0, round((pr_rate / 100.0) * 184))
    iss_rate = round((closed_issues / issues) * 100) if issues > 0 else 0
    iss_bar_w = max(8 if closed_issues > 0 else 0, round((iss_rate / 100.0) * 184))
    priv_c_rate = round((priv_c / max(1, commits)) * 100)
    priv_c_bar_w = max(8 if priv_c > 0 else 0, round((priv_c_rate / 100.0) * 184))
    pub_r_rate = round((m["public_repos"] / max(1, repos)) * 100)
    pub_r_bar_w = max(8 if m["public_repos"] > 0 else 0, round((pub_r_rate / 100.0) * 184))

    commit_title = "Commits &amp; Reviews" if reviews > 0 else "Verified Commits"
    commit_sub = (
        f'{m["public_commits"]} Pub &#183; {priv_c} Priv &#183; {reviews} Rev'
        if reviews > 0
        else f'{m["public_commits"]} Public &#183; {priv_c} Private'
    )

    # Contribution Mix bar (Commits, PRs, Issues, Repos Created)
    mix_total = max(1, commits + prs + issues + created)
    mix_bar_w = 418
    c_w = max(8, round((commits / mix_total) * mix_bar_w))
    p_w = max(8 if prs > 0 else 0, round((prs / mix_total) * mix_bar_w))
    i_w = max(6 if issues > 0 else 0, round((issues / mix_total) * mix_bar_w))
    r_w = max(0, mix_bar_w - c_w - p_w - i_w)
    c_pct = round((commits / mix_total) * 100, 1)
    p_pct = round((prs / mix_total) * 100, 1)
    i_pct = round((issues / mix_total) * 100, 1)
    r_pct = round((created / mix_total) * 100, 1)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 348" width="100%" role="img" aria-label="Engineering Activity Radar and Pull Requests, Issues, and Reviews Breakdown">
  <title>Engineering Activity Radar &amp; PR / Issue Collaboration Breakdown</title>
  <desc>6-axis GitHub activity radar ({commits} commits, {prs} pull requests, {issues} issues, {repos} active repos, {langs} languages, {active_days} active days) with PR merge and issue resolution metrics.</desc>
  <defs>
    <clipPath id="col-clip">
      <rect x="1" y="1" width="898" height="346" rx="12" />
    </clipPath>
    <clipPath id="mix-bar-clip">
      <rect x="442" y="276" width="{mix_bar_w}" height="10" rx="5" />
    </clipPath>
    <clipPath id="col-c1"><rect x="426" y="48"  width="218" height="88" rx="10" /></clipPath>
    <clipPath id="col-c2"><rect x="658" y="48"  width="218" height="88" rx="10" /></clipPath>
    <clipPath id="col-c3"><rect x="426" y="146" width="218" height="86" rx="10" /></clipPath>
    <clipPath id="col-c4"><rect x="658" y="146" width="218" height="86" rx="10" /></clipPath>
    <linearGradient id="col-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0A0F1D" /><stop offset="100%" stop-color="#111827" />
    </linearGradient>
    <linearGradient id="col-card-bg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#172036" /><stop offset="100%" stop-color="#0F172A" />
    </linearGradient>
    <linearGradient id="col-top-rim" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FBBF24" /><stop offset="50%" stop-color="#38BDF8" /><stop offset="100%" stop-color="#10B981" />
    </linearGradient>
    <linearGradient id="col-radar-fill" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.30" />
      <stop offset="100%" stop-color="#10B981" stop-opacity="0.28" />
    </linearGradient>
  </defs>

  <g clip-path="url(#col-clip)">
    <rect width="900" height="348" fill="url(#col-bg)" />
    <rect x="1" y="1" width="898" height="2.5" fill="url(#col-top-rim)" />

    <text x="24" y="32" fill="#F8FAFC" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="13.5" font-weight="600">
      Activity Radar &amp; Collaboration
    </text>
    <rect x="616" y="15" width="260" height="22" rx="6" fill="#162038" stroke="#334155" stroke-width="1" />
    <circle cx="630" cy="26" r="3.2" fill="#10B981" />
    <text x="641" y="29.5" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="9.5" font-weight="500">{escape(m["auth_scope"])} &#183; {escape(m["updated_utc"])}</text>

    <!-- Left Panel: Crisp High-Contrast 6-Axis Radar -->
    <rect x="24" y="48" width="386" height="268" rx="10" fill="url(#col-card-bg)" stroke="#334155" stroke-width="1.15" />
    <text x="40" y="70" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="600">
      6-Axis Delivery Radar <tspan fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9.5" font-weight="500" dx="4">0&#8211;100% scale</tspan>
    </text>
    {''.join(rings_svg)}
    {''.join(spokes_svg)}
    {''.join(active_spokes_svg)}
    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.5" fill="#94A3B8" />
    <polygon points="{data_pts}" fill="url(#col-radar-fill)" stroke="#34D399" stroke-width="2.2" stroke-linejoin="round" />
    {''.join(scale_ticks_svg)}
    {''.join(vertices_svg)}
    {''.join(labels_svg)}

    <!-- Right Panel: 2x2 Elevated KPI Cards with Clipped Top Specular Accents & Visible Tracks -->
    <!-- Card 1: Pull Requests -->
    <g clip-path="url(#col-c1)">
      <rect x="426" y="48" width="218" height="88" fill="url(#col-card-bg)" />
      <rect x="426" y="48" width="218" height="2.5" fill="#38BDF8" />
    </g>
    <rect x="426" y="48" width="218" height="88" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="442" y="68" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">Pull Requests</text>
    <text x="628" y="68" text-anchor="end" fill="#38BDF8" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">{pr_rate}% merged</text>
    <text x="442" y="98" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="26" font-weight="700">{prs}</text>
    <text x="628" y="97" text-anchor="end" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9.2">{merged_prs} merged</text>
    <rect x="442" y="114" width="184" height="5" rx="2.5" fill="#1E293B" stroke="#334155" stroke-width="0.6" />
    <rect x="442" y="114" width="{pr_bar_w}" height="5" rx="2.5" fill="#38BDF8" />

    <!-- Card 2: Issues -->
    <g clip-path="url(#col-c2)">
      <rect x="658" y="48" width="218" height="88" fill="url(#col-card-bg)" />
      <rect x="658" y="48" width="218" height="2.5" fill="#10B981" />
    </g>
    <rect x="658" y="48" width="218" height="88" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="674" y="68" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">Issues Tracked</text>
    <text x="860" y="68" text-anchor="end" fill="#34D399" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">{iss_rate}% closed</text>
    <text x="674" y="98" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="26" font-weight="700">{issues}</text>
    <text x="860" y="97" text-anchor="end" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9.2">{closed_issues} closed &#183; {open_issues} open</text>
    <rect x="674" y="114" width="184" height="5" rx="2.5" fill="#1E293B" stroke="#334155" stroke-width="0.6" />
    <rect x="674" y="114" width="{iss_bar_w}" height="5" rx="2.5" fill="#10B981" />

    <!-- Card 3: Verified Commits -->
    <g clip-path="url(#col-c3)">
      <rect x="426" y="146" width="218" height="86" fill="url(#col-card-bg)" />
      <rect x="426" y="146" width="218" height="2.5" fill="#FBBF24" />
    </g>
    <rect x="426" y="146" width="218" height="86" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="442" y="166" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">{commit_title}</text>
    <text x="628" y="166" text-anchor="end" fill="#FBBF24" font-family="ui-monospace, monospace" font-size="9.2" font-weight="700">{priv_c_rate}% private</text>
    <text x="442" y="195" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="26" font-weight="700">{commits}</text>
    <text x="628" y="194" text-anchor="end" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="8.8">{commit_sub}</text>
    <rect x="442" y="211" width="184" height="5" rx="2.5" fill="#1E293B" stroke="#334155" stroke-width="0.6" />
    <rect x="442" y="211" width="{priv_c_bar_w}" height="5" rx="2.5" fill="#FBBF24" />

    <!-- Card 4: Repositories -->
    <g clip-path="url(#col-c4)">
      <rect x="658" y="146" width="218" height="86" fill="url(#col-card-bg)" />
      <rect x="658" y="146" width="218" height="2.5" fill="#94A3B8" />
    </g>
    <rect x="658" y="146" width="218" height="86" rx="10" fill="none" stroke="#334155" stroke-width="1.15" />
    <text x="674" y="166" fill="#CBD5E1" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="500">Repositories</text>
    <text x="860" y="166" text-anchor="end" fill="#E2E8F0" font-family="ui-monospace, monospace" font-size="9.2" font-weight="700">{pub_r_rate}% public</text>
    <text x="674" y="195" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="26" font-weight="700">{repos}</text>
    <text x="860" y="194" text-anchor="end" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="8.8">{created} new &#183; {m["public_repos"]} Pub / {m["private_repos"]} Priv</text>
    <rect x="674" y="211" width="184" height="5" rx="2.5" fill="#1E293B" stroke="#334155" stroke-width="0.6" />
    <rect x="674" y="211" width="{pub_r_bar_w}" height="5" rx="2.5" fill="#94A3B8" />

    <!-- Bottom Right: Activity Mix Bar (high-contrast triad stripes) -->
    <rect x="426" y="242" width="450" height="74" rx="10" fill="url(#col-card-bg)" stroke="#334155" stroke-width="1.15" />
    <text x="442" y="263" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="11.5" font-weight="600">
      Engineering Activity Mix <tspan fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9.5" font-weight="500" dx="4">({mix_total} verified events)</tspan>
    </text>
    <rect x="442" y="276" width="{mix_bar_w}" height="10" rx="5" fill="#0A0F1D" stroke="#334155" stroke-width="0.7" />
    <g clip-path="url(#mix-bar-clip)">
      <rect x="442" y="276" width="{c_w}" height="10" fill="#10B981" />
      <rect x="{442 + c_w}" y="276" width="{p_w}" height="10" fill="#38BDF8" />
      <rect x="{442 + c_w + p_w}" y="276" width="{i_w}" height="10" fill="#FBBF24" />
      <rect x="{442 + c_w + p_w + i_w}" y="276" width="{r_w}" height="10" fill="#94A3B8" />
    </g>
    <g font-family="ui-monospace, monospace" font-size="9">
      <circle cx="446" cy="302" r="3.2" fill="#10B981" />
      <text x="454" y="305" fill="#E2E8F0">Commits <tspan fill="#94A3B8">{c_pct}%</tspan></text>
      <circle cx="556" cy="302" r="3.2" fill="#38BDF8" />
      <text x="564" y="305" fill="#E2E8F0">PRs <tspan fill="#94A3B8">{p_pct}%</tspan></text>
      <circle cx="640" cy="302" r="3.2" fill="#FBBF24" />
      <text x="648" y="305" fill="#E2E8F0">Issues <tspan fill="#94A3B8">{i_pct}%</tspan></text>
      <circle cx="734" cy="302" r="3.2" fill="#94A3B8" />
      <text x="742" y="305" fill="#E2E8F0">Created <tspan fill="#94A3B8">{r_pct}%</tspan></text>
    </g>

    <text x="24" y="335" fill="#94A3B8" font-family="system-ui, -apple-system, sans-serif" font-size="9.5">
      Normalized 6-axis radar (Commits/1000, PRs/75, Issues/40, Repos/20, Langs/8, ActiveDays/60) with deduplicated private PR &amp; issue counts.
    </text>
  </g>
  <rect x="1" y="1" width="898" height="346" rx="12" fill="none" stroke="#334155" stroke-width="1.3" />
</svg>
'''


def render_repositories_svg(m: dict[str, Any]) -> str:
    """Render assets/analytics-repositories.svg (900x268): Repository growth & public activity."""
    q_counts = m["quarter_counts"]
    max_q = max(q_counts.values(), default=1) or 1
    q_bars = []
    q_keys = ["Q1", "Q2", "Q3", "Q4"]
    for idx, qk in enumerate(q_keys):
        qv = q_counts[qk]
        bx = 42 + idx * 62
        bh = 4 if qv == 0 else max(8, round((qv / max_q) * 48))
        by = 192 - bh
        is_peak_q = qv == max_q and qv > 0
        bar_col = "#10B981" if is_peak_q else "#38BDF8"
        bar_op = "1" if is_peak_q else "0.75"
        val_col = "#34D399" if is_peak_q else "#BAE6FD"
        q_bars.append(
            f'<text x="{bx + 18}" y="{by - 4}" text-anchor="middle" fill="{val_col}" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">{qv}</text>\n'
            f'      <rect x="{bx}" y="{by}" width="36" height="{bh}" rx="4" fill="{bar_col}" fill-opacity="{bar_op}" />\n'
            f'      <text x="{bx + 18}" y="206" text-anchor="middle" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9.5">{qk}</text>'
        )

    rows_svg = []
    top_repos = m["top_public_repos"]
    for idx, r in enumerate(top_repos):
        ry = 104 + idx * 24
        bg = "#1B253A" if idx % 2 == 0 else "#131C30"
        name = r["name"]
        if len(name) > 33:
            name = name[:31] + ".."
        lang = r["lang"][:11]
        commits_lbl = f'{r["commits"]} commits' if r["commits"] != 1 else "1 commit"
        extra = f' &#183; {r["prs"]} PRs' if r["prs"] > 0 else (f' &#183; {r["forks"]} fork' if r["forks"] > 0 else "")
        rows_svg.append(
            f'<rect x="338" y="{ry - 14}" width="526" height="21" rx="4" fill="{bg}" stroke="#26334D" stroke-width="0.5" />\n'
            f'      <text x="346" y="{ry}" fill="#F8FAFC" font-family="ui-monospace, monospace" font-size="9.5" font-weight="600">{escape(name)}</text>\n'
            f'      <text x="576" y="{ry}" fill="#93C5FD" font-family="ui-monospace, monospace" font-size="9.5">{escape(lang)}</text>\n'
            f'      <text x="672" y="{ry}" fill="#34D399" font-family="ui-monospace, monospace" font-size="9.5" font-weight="600">{commits_lbl}{extra}</text>\n'
            f'      <text x="854" y="{ry}" text-anchor="end" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="9.5">{escape(r["pushed"])}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 268" width="100%" role="img" aria-label="Repository Portfolio Analytics: Quarterly Growth and Most Active Public Repositories">
  <title>Repository Portfolio &amp; Development Activity</title>
  <desc>Quarterly repository creation trends across {m["target_year"]} and public non-fork repository activity separating commit depth from last pushed dates.</desc>
  <defs>
    <clipPath id="rep-card-clip">
      <rect x="1" y="1" width="898" height="266" rx="12" />
    </clipPath>
    <linearGradient id="rep-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0A0F1D" /><stop offset="100%" stop-color="#111827" />
    </linearGradient>
    <linearGradient id="rep-card-bg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#172036" /><stop offset="100%" stop-color="#0F172A" />
    </linearGradient>
    <linearGradient id="rep-top-rim" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FBBF24" /><stop offset="50%" stop-color="#38BDF8" /><stop offset="100%" stop-color="#10B981" />
    </linearGradient>
  </defs>

  <g clip-path="url(#rep-card-clip)">
    <rect x="1" y="1" width="898" height="266" fill="url(#rep-bg)" />
    <rect x="1" y="1" width="898" height="2.5" fill="url(#rep-top-rim)" />

    <text x="24" y="31" fill="#F8FAFC" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="13.5" font-weight="600">
      Repository Portfolio &amp; Activity
    </text>
    <rect x="640" y="15" width="236" height="22" rx="6" fill="#162038" stroke="#334155" stroke-width="1" />
    <circle cx="653" cy="26" r="3.2" fill="#10B981" />
    <text x="663" y="29.5" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="9.5" font-weight="500">NON-FORK &#183; {escape(m["updated_utc"])}</text>

    <!-- Left Panel: Creation Growth & Portfolio Breakdown -->
    <rect x="24" y="46" width="286" height="196" rx="10" fill="url(#rep-card-bg)" stroke="#334155" stroke-width="1.15" />
    <text x="40" y="68" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="600">Repository Growth ({escape(m["target_year"])})</text>
    <text x="40" y="88" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="10">
      Active: <tspan fill="#F8FAFC" font-weight="700">{m["total_repos"]}</tspan> ({m["public_repos"]} Pub / {m["private_repos"]} Priv)
    </text>
    <text x="40" y="105" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="10">
      PRs: <tspan fill="#34D399" font-weight="700">{m["pull_requests"]}</tspan> ({m["merged_prs"]} merged) &#183; New: <tspan fill="#FDE68A" font-weight="700">{m["repos_created"]}</tspan>
    </text>
    <line x1="40" y1="192" x2="294" y2="192" stroke="#334155" stroke-width="1.1" />
    {''.join(q_bars)}
    <text x="40" y="227" fill="#94A3B8" font-family="system-ui, sans-serif" font-size="9.5">
      Private repo totals aggregated; names withheld.
    </text>

    <!-- Right Panel: Featured & Active Public Repositories -->
    <rect x="324" y="46" width="552" height="196" rx="10" fill="url(#rep-card-bg)" stroke="#334155" stroke-width="1.15" />
    <text x="342" y="68" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="600">Active Public Repositories (Commit Depth vs Last Push)</text>
    <text x="346" y="85" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9" font-weight="600">REPOSITORY</text>
    <text x="576" y="85" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9" font-weight="600">STACK</text>
    <text x="672" y="85" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9" font-weight="600">DEFAULT BRANCH</text>
    <text x="854" y="85" text-anchor="end" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="9" font-weight="600">LAST PUSH</text>
    {''.join(rows_svg)}

    <text x="24" y="256" fill="#94A3B8" font-family="system-ui, -apple-system, sans-serif" font-size="10">
      Note: Last push dates include clean releases and migrations; default-branch commit counts reflect sustained commit history.
    </text>
  </g>
  <rect x="1" y="1" width="898" height="266" rx="12" fill="none" stroke="#334155" stroke-width="1.3" />
</svg>
'''


def validate_svg_safe(svg_text: str, forbidden_tokens: tuple[str, ...] = ()) -> None:
    """Validate XML well-formedness and ensure zero scripts or leaked tokens exist."""
    lower = svg_text.lower()
    if "<script" in lower or "<foreignobject" in lower:
        raise ValueError("Forbidden SVG element detected (<script> or <foreignObject>).")
    for pat in SECRET_PATTERNS:
        if pat.search(svg_text):
            raise ValueError("Potential GitHub credential pattern detected inside rendered SVG.")
    for secret in forbidden_tokens:
        if secret and secret in svg_text:
            raise ValueError("Resolved credential string leaked into SVG output.")
    ET.fromstring(svg_text)


def atomic_write_text(target: Path, content: str) -> bool:
    """Atomically write text file via temp file if content changed; return True if updated."""
    if target.exists():
        existing = target.read_text(encoding="utf-8")
        if existing == content:
            return False

    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=f".{target.stem}-", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
    return True


def run_generation(
    assets_dir: Path = ASSETS_DIR,
    soft_fail: bool = False,
    allow_public_only: bool = False,
    dry_run: bool = False,
) -> int:
    """Execute end-to-end GraphQL telemetry fetch, validation, and atomic SVG rendering."""
    try:
        token = resolve_token()
        user = fetch_user_with_pagination(token, USERNAME)
    except AnalyticsFetchError as exc:
        print(f"[analytics] Fetch warning: {exc}", file=sys.stderr)
        if soft_fail:
            print("[analytics] Preserving existing validated SVG assets (--soft-fail).", file=sys.stderr)
            return 0
        return 1

    metrics = compute_metrics(user)

    running_in_actions = os.environ.get("GITHUB_ACTIONS", "") == "true"
    has_private_token = bool(os.environ.get("PROFILE_STATS_TOKEN", "").strip())
    if running_in_actions and not has_private_token and not allow_public_only and metrics["auth_scope"] == "PUBLIC ONLY":
        print("[analytics] Preserving private-inclusive SVG baseline (no PROFILE_STATS_TOKEN in Actions).")
        return 0

    rendered = {
        "analytics-telemetry.svg": render_telemetry_svg(metrics),
        "analytics-collaboration.svg": render_collaboration_radar_svg(metrics),
        "analytics-streak.svg": render_streak_svg(metrics),
        "analytics-insights.svg": render_insights_svg(metrics),
        "analytics-repositories.svg": render_repositories_svg(metrics),
    }

    for name, svg in rendered.items():
        validate_svg_safe(svg, forbidden_tokens=(token,))

    if dry_run:
        print(f"[analytics] Dry run validated 5 SVGs ({metrics['auth_scope']}, repos={metrics['total_repos']}).")
        return 0

    updated_files = []
    for name, svg in rendered.items():
        path = assets_dir / name
        if atomic_write_text(path, svg):
            updated_files.append(f"{name} ({path.stat().st_size} B)")

    changed_msg = ", ".join(updated_files) if updated_files else "no content diff"
    print(
        f"[analytics] scope={metrics['auth_scope']} | total={metrics['total_contributions']} | "
        f"repos={metrics['total_repos']} | streak={metrics['current_streak']}d/{metrics['longest_streak']}d | "
        f"updated=[{changed_msg}]"
    )
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate GitHub Analytics SVGs.")
    parser.add_argument("--soft-fail", action="store_true", help="Exit 0 and preserve previous SVGs if API fails.")
    parser.add_argument("--allow-public-only", action="store_true", help="Allow overwriting private-inclusive SVGs when private data is absent.")
    parser.add_argument("--dry-run", action="store_true", help="Validate GraphQL payload and SVG XML without writing files.")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    sys.exit(
        run_generation(
            soft_fail=args.soft_fail,
            allow_public_only=args.allow_public_only,
            dry_run=args.dry_run,
        )
    )
