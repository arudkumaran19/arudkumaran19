#!/usr/bin/env python3
"""Generate dark-charcoal GitHub Analytics & Insights SVGs from live GraphQL data.

Queries GitHub's GraphQL API for public + private contribution counts, monthly
cadence, weekday rhythm, streak metrics, and repository language byte totals,
then renders:
  - assets/analytics-telemetry.svg
  - assets/analytics-insights.svg
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_ACTOR_OVERRIDE") or "arudkumaran19"
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    repositories(first: 100, ownerAffiliations: [OWNER, COLLABORATOR]) {
      totalCount
      nodes {
        name
        isPrivate
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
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


def resolve_token() -> str:
    """Resolve a GitHub API token from env vars or local gh CLI."""
    for key in ("PROFILE_STATS_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
        val = os.environ.get(key, "").strip()
        if val:
            return val
    res = subprocess.run(
        ["gh", "auth", "token"],
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def fetch_graphql(token: str, login: str) -> dict[str, Any]:
    """Execute the GitHub GraphQL user metrics query."""
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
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
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int]:
    """Return (current_streak_days, longest_streak_days) sorted chronologically."""
    ordered = sorted(days, key=lambda d: d["date"])
    longest = 0
    running = 0
    for d in ordered:
        if d["contributionCount"] > 0:
            running += 1
            if running > longest:
                longest = running
        else:
            running = 0

    # Current streak allows today (last item) to still be 0 if yesterday had activity
    current = 0
    idx = len(ordered) - 1
    if idx >= 0 and ordered[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and ordered[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1
    return current, longest


def compute_metrics(user: dict[str, Any]) -> dict[str, Any]:
    """Aggregate KPI, language, monthly, and weekday metrics from GraphQL payload."""
    repos = user["repositories"]["nodes"]
    public_repos = sum(1 for r in repos if not r["isPrivate"])
    private_repos = sum(1 for r in repos if r["isPrivate"])

    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])

    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    peak_day = max(days, key=lambda d: d["contributionCount"])
    current_streak, longest_streak = compute_streaks(days)

    # Monthly aggregation (keep up to last 9 months ending at latest non-empty or current month)
    monthly_map: dict[str, int] = defaultdict(int)
    for d in days:
        ym = d["date"][:7]
        monthly_map[ym] += d["contributionCount"]
    sorted_months = sorted(monthly_map.items())
    first_non_zero = next((i for i, (_, v) in enumerate(sorted_months) if v > 0), 0)
    active_months = sorted_months[max(0, first_non_zero):]
    if len(active_months) > 10:
        active_months = active_months[-10:]

    # Weekday totals (0=Sun..6=Sat)
    weekday_map: dict[int, int] = defaultdict(int)
    for d in days:
        weekday_map[int(d["weekday"])] += d["contributionCount"]

    # Language bytes grouped cleanly
    raw_langs: dict[str, int] = defaultdict(int)
    for r in repos:
        for edge in r["languages"]["edges"]:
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

    # Trim legend cleanly to at most 8 segments
    if len(grouped_langs) > 8:
        head = grouped_langs[:7]
        tail_sum = sum(x[1] for x in grouped_langs[7:])
        head.append(("Other", tail_sum, "#94A3B8"))
        grouped_langs = head

    lang_segments = []
    for label, size, color in grouped_langs:
        pct = round((size / total_lang_bytes) * 100.0, 1)
        lang_segments.append({"label": label, "bytes": size, "pct": pct, "color": color})

    peak_weekday_idx = max(range(7), key=lambda w: weekday_map[w])
    weekend_total = weekday_map[0] + weekday_map[6]
    total_cal = max(1, int(cal["totalContributions"]))
    private_count = int(contrib["restrictedContributionsCount"])
    public_commits = int(contrib["totalCommitContributions"])

    # Recent active month momentum calculation (ignore empty partial leading month)
    mom_label = "ACTIVE BUILD PHASE"
    non_zero_months = [(ym, v) for ym, v in active_months if v > 0]
    if len(non_zero_months) >= 2:
        prev_v = non_zero_months[-2][1]
        curr_v = non_zero_months[-1][1]
        growth = round(((curr_v - prev_v) / prev_v) * 100)
        sign = "+" if growth >= 0 else ""
        m_abbr = MONTH_ABBR.get(non_zero_months[-1][0][5:], "").upper()
        mom_label = f"{m_abbr} SURGE: {sign}{growth}% MO/MO"

    peak_dt = datetime.strptime(peak_day["date"], "%Y-%m-%d")
    peak_date_str = f"{peak_dt.strftime('%b')} {peak_dt.day}"

    return {
        "total_contributions": int(cal["totalContributions"]),
        "public_commits": public_commits,
        "private_contributions": private_count,
        "total_repos": int(user["repositories"]["totalCount"]),
        "public_repos": public_repos,
        "private_repos": private_repos,
        "active_days": active_days,
        "peak_day_count": int(peak_day["contributionCount"]),
        "peak_day_date": peak_date_str,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "pull_requests": int(contrib["totalPullRequestContributions"]),
        "repos_created": int(contrib["totalRepositoryContributions"]),
        "lang_segments": lang_segments,
        "total_lang_bytes": total_lang_bytes,
        "monthly": active_months,
        "weekday": weekday_map,
        "peak_weekday_name": WEEKDAY_FULL[peak_weekday_idx],
        "peak_weekday_pct": round((weekday_map[peak_weekday_idx] / total_cal) * 100),
        "weekend_pct": round((weekend_total / total_cal) * 100),
        "private_pct": round((private_count / total_cal) * 100),
        "mom_label": mom_label,
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def render_telemetry_svg(m: dict[str, Any]) -> str:
    """Render assets/analytics-telemetry.svg (900x250)."""
    bar_x = 40
    bar_w = 820
    cursor = bar_x
    bar_rects = []
    segs = m["lang_segments"]
    total_bytes = m["total_lang_bytes"]
    for idx, seg in enumerate(segs):
        if idx == len(segs) - 1:
            w = max(4, (bar_x + bar_w) - cursor)
        else:
            w = max(6, round((seg["bytes"] / total_bytes) * bar_w))
        bar_rects.append(f'<rect x="{cursor}" y="182" width="{w}" height="10" fill="{seg["color"]}" />')
        cursor += w

    # Compute proportional x offsets across 820px for crisp spacing
    legend_svg = []
    short_labels = [seg["label"].replace("Jupyter Notebook", "Jupyter") for seg in segs]
    widths = [18 + (len(lbl) + len(f"{seg['pct']}%") + 1) * 6.0 for lbl, seg in zip(short_labels, segs)]
    total_used = sum(widths)
    extra_gap = max(6.0, (bar_w - total_used) / max(1, len(segs) - 1)) if len(segs) > 1 else 0.0
    lx = float(bar_x)
    for lbl, seg, w_est in zip(short_labels, segs, widths):
        cx = round(lx + 4, 1)
        tx = round(lx + 14, 1)
        pct_str = f"{seg['pct']}%"
        legend_svg.append(
            f'<circle cx="{cx}" cy="212" r="4" fill="{seg["color"]}" />\n'
            f'      <text x="{tx}" y="216" fill="#E2E8F0">{escape(lbl)} <tspan fill="#94A3B8">{pct_str}</tspan></text>'
        )
        lx += w_est + extra_gap

    private_note = (
        f'{m["public_commits"]} Public &#183; {m["private_contributions"]} Private'
        if m["private_contributions"] > 0
        else f'{m["public_commits"]} Public Commits'
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 250" width="100%" role="img" aria-label="GitHub Engineering Telemetry Dashboard across {m["total_repos"]} Public and Private Repositories">
  <defs>
    <linearGradient id="tel-top-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#8B5CF6" />
      <stop offset="35%" stop-color="#3B82F6" />
      <stop offset="70%" stop-color="#14B8A6" />
      <stop offset="100%" stop-color="#10B981" />
    </linearGradient>
    <clipPath id="tel-card-clip">
      <rect x="1" y="1" width="898" height="248" rx="12" />
    </clipPath>
    <clipPath id="lang-bar-clip">
      <rect x="{bar_x}" y="182" width="{bar_w}" height="10" rx="5" />
    </clipPath>
  </defs>

  <g clip-path="url(#tel-card-clip)">
    <rect x="1" y="1" width="898" height="248" fill="#090D16" />
    <rect x="1" y="1" width="898" height="3.5" fill="url(#tel-top-grad)" />

    <!-- Eyebrow & Sync Pill -->
    <text x="24" y="31" fill="#A78BFA" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="0.8">
      LIVE ENGINEERING TELEMETRY // PUBLIC + PRIVATE GITHUB ACTIVITY
    </text>
    <rect x="702" y="15" width="174" height="22" rx="6" fill="#111827" stroke="#1E293B" stroke-width="1" />
    <circle cx="716" cy="26" r="3.5" fill="#10B981" />
    <text x="727" y="30" fill="#CBD5E1" font-family="ui-monospace, monospace" font-size="10" font-weight="600">SYNCED {escape(m["updated_utc"])}</text>

    <!-- KPI 1: Total Contributions -->
    <g>
      <rect x="24" y="48" width="201" height="86" rx="10" fill="#111827" stroke="#8B5CF6" stroke-opacity="0.45" stroke-width="1.2" />
      <rect x="24" y="48" width="4" height="86" rx="2" fill="#8B5CF6" />
      <text x="40" y="69" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10" font-weight="700" letter-spacing="0.6">TOTAL CONTRIBUTIONS</text>
      <text x="40" y="102" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="27" font-weight="800">{m["total_contributions"]}</text>
      <text x="40" y="121" fill="#C4B5FD" font-family="ui-monospace, monospace" font-size="10.5">{private_note}</text>
    </g>

    <!-- KPI 2: Repositories -->
    <g>
      <rect x="241" y="48" width="201" height="86" rx="10" fill="#111827" stroke="#14B8A6" stroke-opacity="0.45" stroke-width="1.2" />
      <rect x="241" y="48" width="4" height="86" rx="2" fill="#14B8A6" />
      <text x="257" y="69" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10" font-weight="700" letter-spacing="0.6">REPOSITORIES</text>
      <text x="257" y="102" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="27" font-weight="800">{m["total_repos"]}</text>
      <text x="257" y="121" fill="#5EEAD4" font-family="ui-monospace, monospace" font-size="10.5">{m["public_repos"]} Public &#183; {m["private_repos"]} Private</text>
    </g>

    <!-- KPI 3: Peak Day Velocity -->
    <g>
      <rect x="458" y="48" width="201" height="86" rx="10" fill="#111827" stroke="#10B981" stroke-opacity="0.45" stroke-width="1.2" />
      <rect x="458" y="48" width="4" height="86" rx="2" fill="#10B981" />
      <text x="474" y="69" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10" font-weight="700" letter-spacing="0.6">PEAK SINGLE-DAY</text>
      <text x="474" y="102" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="27" font-weight="800">{m["peak_day_count"]}</text>
      <text x="474" y="121" fill="#6EE7B7" font-family="ui-monospace, monospace" font-size="10.5">{m["active_days"]} Active Days &#183; {escape(m["peak_day_date"])}</text>
    </g>

    <!-- KPI 4: Active Streak & PRs -->
    <g>
      <rect x="675" y="48" width="201" height="86" rx="10" fill="#111827" stroke="#F59E0B" stroke-opacity="0.45" stroke-width="1.2" />
      <rect x="675" y="48" width="4" height="86" rx="2" fill="#F59E0B" />
      <text x="691" y="69" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10" font-weight="700" letter-spacing="0.6">STREAK &amp; PULL REQUESTS</text>
      <text x="691" y="102" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="27" font-weight="800">{m["current_streak"]}d <tspan fill="#FCD34D" font-size="18" font-weight="700">&#183; {m["pull_requests"]} PRs</tspan></text>
      <text x="691" y="121" fill="#FDE68A" font-family="ui-monospace, monospace" font-size="10.5">Longest {m["longest_streak"]}d &#183; {m["repos_created"]} Repos New</text>
    </g>

    <!-- Full-Width Polyglot Language Footprint Strip -->
    <rect x="24" y="148" width="852" height="84" rx="10" fill="#111827" stroke="#1E293B" stroke-width="1.2" />
    <text x="40" y="170" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10.5" font-weight="700" letter-spacing="0.6">
      POLYGLOT CODEBASE FOOTPRINT ACROSS ALL {m["total_repos"]} OWNED &amp; COLLABORATIVE REPOSITORIES
    </text>

    <g clip-path="url(#lang-bar-clip)">
      {''.join(bar_rects)}
    </g>

    <g font-family="ui-monospace, monospace" font-size="10">
      {'      '.join(legend_svg)}
    </g>
  </g>
  <rect x="1" y="1" width="898" height="248" rx="12" fill="none" stroke="#1E293B" stroke-width="1.3" />
</svg>
'''


def render_insights_svg(m: dict[str, Any]) -> str:
    """Render assets/analytics-insights.svg (900x246) with monthly bars & weekday rhythm."""
    months = m["monthly"]
    max_month = max((v for _, v in months), default=1) or 1

    # Left panel chart area: x=42..416 (width=374), y=92..182 (max bar height=82)
    chart_left = 44
    chart_w = 370
    n_m = max(1, len(months))
    step = chart_w / n_m
    bar_w = min(28, max(14, round(step * 0.56)))
    base_y = 178
    max_bar_h = 80

    month_bars = []
    for idx, (ym, val) in enumerate(months):
        bx = round(chart_left + idx * step + (step - bar_w) / 2, 1)
        bh = 3 if val == 0 else max(6, round((val / max_month) * max_bar_h))
        by = base_y - bh
        is_peak = val == max_month and val > 0
        fill = "url(#bar-peak-grad)" if is_peak else ("#3B82F6" if val >= 25 else "#1E293B")
        op = "1" if val > 0 else "0.65"
        lbl = MONTH_ABBR.get(ym[5:], ym[5:])
        cx = round(bx + bar_w / 2, 1)
        val_txt = ""
        if val > 0:
            v_color = "#5EEAD4" if is_peak else "#94A3B8"
            val_txt = f'<text x="{cx}" y="{by - 5}" text-anchor="middle" fill="{v_color}" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">{val}</text>'
        month_bars.append(
            f'{val_txt}\n'
            f'      <rect x="{bx}" y="{by}" width="{bar_w}" height="{bh}" rx="3.5" fill="{fill}" fill-opacity="{op}" />\n'
            f'      <text x="{cx}" y="194" text-anchor="middle" fill="#64748B" font-family="ui-monospace, monospace" font-size="9.5">{lbl}</text>'
        )

    # Right panel weekday bars: x=480..856, 7 rows y=82..188
    weekday = m["weekday"]
    max_wd = max(weekday.values(), default=1) or 1
    wd_rows = []
    track_x = 516
    track_w = 296
    for row_i, wd in enumerate(DISPLAY_WEEKDAY_ORDER):
        ry = 80 + row_i * 17
        val = weekday[wd]
        bw = 4 if val == 0 else max(8, round((val / max_wd) * track_w))
        is_top = val == max_wd and val > 0
        bar_col = "#10B981" if is_top else ("#8B5CF6" if val >= max_wd * 0.25 else "#38BDF8")
        name_col = "#F8FAFC" if is_top else "#94A3B8"
        val_col = "#6EE7B7" if is_top else "#CBD5E1"
        wd_rows.append(
            f'<text x="476" y="{ry + 9}" fill="{name_col}" font-family="ui-monospace, monospace" font-size="10" font-weight="600">{WEEKDAY_NAMES[wd]}</text>\n'
            f'      <rect x="{track_x}" y="{ry}" width="{track_w}" height="10" rx="5" fill="#090D16" />\n'
            f'      <rect x="{track_x}" y="{ry}" width="{bw}" height="10" rx="5" fill="{bar_col}" />\n'
            f'      <text x="858" y="{ry + 9}" text-anchor="end" fill="{val_col}" font-family="ui-monospace, monospace" font-size="10" font-weight="700">{val}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 250" width="100%" role="img" aria-label="Engineering Insights: Monthly Contribution Momentum and Weekday Build Rhythm">
  <defs>
    <linearGradient id="ins-top-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14B8A6" />
      <stop offset="50%" stop-color="#3B82F6" />
      <stop offset="100%" stop-color="#8B5CF6" />
    </linearGradient>
    <linearGradient id="bar-peak-grad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#2DD4BF" />
      <stop offset="100%" stop-color="#0D9488" />
    </linearGradient>
    <clipPath id="ins-card-clip">
      <rect x="1" y="1" width="898" height="248" rx="12" />
    </clipPath>
  </defs>

  <g clip-path="url(#ins-card-clip)">
    <rect x="1" y="1" width="898" height="248" fill="#090D16" />
    <rect x="1" y="1" width="898" height="3.5" fill="url(#ins-top-grad)" />

    <text x="24" y="31" fill="#2DD4BF" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="0.8">
      ENGINEERING INSIGHTS // VELOCITY TRAJECTORY &amp; CODING RHYTHM
    </text>

    <!-- Left Card: Monthly Momentum -->
    <rect x="24" y="46" width="418" height="160" rx="10" fill="#111827" stroke="#1E293B" stroke-width="1.2" />
    <text x="40" y="68" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="13" font-weight="700">Monthly Build Momentum (2026)</text>
    <line x1="40" y1="178" x2="424" y2="178" stroke="#1E293B" stroke-width="1" />
    <line x1="40" y1="138" x2="424" y2="138" stroke="#1E293B" stroke-dasharray="3 3" stroke-width="0.9" />
    {''.join(month_bars)}

    <!-- Right Card: Weekday Engineering Rhythm -->
    <rect x="458" y="46" width="418" height="160" rx="10" fill="#111827" stroke="#1E293B" stroke-width="1.2" />
    <text x="476" y="68" fill="#F8FAFC" font-family="system-ui, -apple-system, sans-serif" font-size="13" font-weight="700">Weekly Engineering Rhythm (Mon-Sun)</text>
    {''.join(wd_rows)}

    <!-- Bottom Behavioral Insight Pills (3 across 852px -> each 274px, gap 15px) -->
    <rect x="24" y="216" width="274" height="22" rx="6" fill="#042F2E" fill-opacity="0.65" stroke="#14B8A6" stroke-opacity="0.45" stroke-width="1" />
    <text x="161" y="230.5" text-anchor="middle" fill="#5EEAD4" font-family="ui-monospace, monospace" font-size="10" font-weight="700">PEAK DAY: {escape(m["peak_weekday_name"].upper())} ({m["peak_weekday_pct"]}% SHARE)</text>

    <rect x="313" y="216" width="274" height="22" rx="6" fill="#1E1B4B" fill-opacity="0.7" stroke="#8B5CF6" stroke-opacity="0.45" stroke-width="1" />
    <text x="450" y="230.5" text-anchor="middle" fill="#C4B5FD" font-family="ui-monospace, monospace" font-size="10" font-weight="700">{escape(m["mom_label"])}</text>

    <rect x="602" y="216" width="274" height="22" rx="6" fill="#064E3B" fill-opacity="0.45" stroke="#10B981" stroke-opacity="0.45" stroke-width="1" />
    <text x="739" y="230.5" text-anchor="middle" fill="#6EE7B7" font-family="ui-monospace, monospace" font-size="10" font-weight="700">DEEP PRIVATE R&amp;D: {m["private_pct"]}% &#183; WEEKEND {m["weekend_pct"]}%</text>
  </g>
  <rect x="1" y="1" width="898" height="248" rx="12" fill="none" stroke="#1E293B" stroke-width="1.3" />
</svg>
'''


def main() -> int:
    token = resolve_token()
    user = fetch_graphql(token, USERNAME)
    metrics = compute_metrics(user)

    has_private_scope = os.environ.get("PROFILE_STATS_TOKEN", "").strip() != "" or os.environ.get("GITHUB_ACTIONS", "") != "true"
    if os.environ.get("GITHUB_ACTIONS", "") == "true" and not has_private_scope and metrics["private_contributions"] == 0:
        print("Skipping overwrite: running in Actions without PROFILE_STATS_TOKEN and existing SVGs hold private-inclusive counts.")
        return 0

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    telemetry_path = ASSETS_DIR / "analytics-telemetry.svg"
    insights_path = ASSETS_DIR / "analytics-insights.svg"

    telemetry_path.write_text(render_telemetry_svg(metrics), encoding="utf-8")
    insights_path.write_text(render_insights_svg(metrics), encoding="utf-8")

    print(
        f"Generated telemetry ({telemetry_path.stat().st_size} B) & insights ({insights_path.stat().st_size} B): "
        f"total={metrics['total_contributions']}, repos={metrics['total_repos']}, "
        f"streak={metrics['current_streak']}d/{metrics['longest_streak']}d, peak={metrics['peak_day_count']} ({metrics['peak_day_date']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
