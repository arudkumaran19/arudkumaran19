"""Unit and reliability tests for scripts/generate_analytics.py."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_analytics as ga  # noqa: E402


def _make_repo(
    name: str,
    private: bool = False,
    is_fork: bool = False,
    is_archived: bool = False,
    stars: int = 0,
    forks: int = 0,
    commits: int = 5,
    lang: str = "Python",
    lang_bytes: int = 1000,
    created: str = "2026-06-15T00:00:00Z",
    pushed: str = "2026-11-29T00:00:00Z",
) -> dict:
    return {
        "name": name,
        "nameWithOwner": f"arudkumaran19/{name}",
        "isPrivate": private,
        "isFork": is_fork,
        "isArchived": is_archived,
        "stargazerCount": stars,
        "forkCount": forks,
        "pushedAt": pushed,
        "createdAt": created,
        "issues": {"totalCount": 0},
        "pullRequests": {"totalCount": 1},
        "defaultBranchRef": {"target": {"history": {"totalCount": commits}}},
        "primaryLanguage": {"name": lang},
        "languages": {"edges": [{"size": lang_bytes, "node": {"name": lang}}]},
    }


def _make_user_payload(repos: list[dict], has_next: bool = False, cursor: str | None = None) -> dict:
    days = [
        {"date": "2026-09-10", "weekday": 4, "contributionCount": 10},
        {"date": "2026-10-15", "weekday": 4, "contributionCount": 20},
        {"date": "2026-11-28", "weekday": 6, "contributionCount": 5},
        {"date": "2026-11-29", "weekday": 0, "contributionCount": 15},
        {"date": "2026-11-30", "weekday": 1, "contributionCount": 0},
    ]
    return {
        "data": {
            "user": {
                "createdAt": "2026-02-26T00:00:00Z",
                "repositories": {
                    "totalCount": len(repos),
                    "pageInfo": {"hasNextPage": has_next, "endCursor": cursor},
                    "nodes": repos,
                },
                "contributionsCollection": {
                    "totalCommitContributions": 30,
                    "restrictedContributionsCount": 20,
                    "totalPullRequestContributions": 4,
                    "totalIssueContributions": 1,
                    "totalPullRequestReviewContributions": 2,
                    "totalRepositoryContributions": 3,
                    "contributionCalendar": {
                        "totalContributions": 50,
                        "weeks": [{"contributionDays": days}],
                    },
                },
            }
        }
    }


class FakeResponse:
    def __init__(self, body: dict, headers: dict[str, str] | None = None):
        self._raw = json.dumps(body).encode("utf-8")
        self.headers = headers or {"X-RateLimit-Remaining": "4999"}

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class AnalyticsTests(unittest.TestCase):
    def test_pagination_merges_multiple_pages(self):
        page1 = _make_user_payload([_make_repo("alpha", commits=40)], has_next=True, cursor="CUR1")
        page2 = {
            "data": {
                "user": {
                    "repositories": {
                        "pageInfo": {"hasNextPage": False, "endCursor": None},
                        "nodes": [_make_repo("beta", commits=25)],
                    }
                }
            }
        }
        responses = [FakeResponse(page1), FakeResponse(page2)]

        def fake_opener(req, timeout=20):
            return responses.pop(0)

        user = ga.fetch_user_with_pagination("test_tok", "arudkumaran19", opener=fake_opener, sleep_fn=lambda _: None)
        names = [n["name"] for n in user["repositories"]["nodes"]]
        self.assertEqual(names, ["alpha", "beta"])

    def test_excludes_forks_archived_and_private_or_excluded_names(self):
        repos = [
            _make_repo("inventory-management-system", commits=102, stars=3, forks=1),
            _make_repo("CANOPIQ", private=True, commits=99, lang="Java", lang_bytes=5000),
            _make_repo("medistock", commits=211, lang="C#", lang_bytes=2000),  # excluded from public list
            _make_repo("old-fork", is_fork=True, stars=99, commits=500, lang="Ruby", lang_bytes=99999),
            _make_repo("old-archive", is_archived=True, stars=50, commits=300, lang="Go", lang_bytes=99999),
        ]
        user = _make_user_payload(repos)["data"]["user"]
        metrics = ga.compute_metrics(user, now_utc=datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc))

        # Forks and archived repos must be excluded from total_repos, stars, and languages
        self.assertEqual(metrics["total_repos"], 3)
        self.assertEqual(metrics["public_repos"], 2)
        self.assertEqual(metrics["private_repos"], 1)
        self.assertEqual(metrics["fork_or_archived"], 2)
        self.assertEqual(metrics["total_stars"], 3)
        self.assertEqual(metrics["total_forks"], 1)
        # Deduplicated verified commits: 30 public + (20 restricted - 1 private PR - 0 private issues) = 49
        self.assertEqual(metrics["private_commits"], 19)
        self.assertEqual(metrics["verified_commits"], 49)
        self.assertEqual(metrics["total_contributions"], 50)
        lang_labels = {seg["label"] for seg in metrics["lang_segments"]}
        self.assertNotIn("Ruby", lang_labels)
        self.assertNotIn("Go", lang_labels)

        # Public portfolio table must exclude private repos and excluded repo names
        public_names = {r["name"] for r in metrics["top_public_repos"]}
        self.assertEqual(public_names, {"inventory-management-system"})

    def test_streak_allows_zero_today_utc_and_tracks_longest(self):
        days = [
            {"date": "2026-11-20", "weekday": 5, "contributionCount": 2},
            {"date": "2026-11-21", "weekday": 6, "contributionCount": 4},
            {"date": "2026-11-22", "weekday": 0, "contributionCount": 0},
            {"date": "2026-11-27", "weekday": 5, "contributionCount": 1},
            {"date": "2026-11-28", "weekday": 6, "contributionCount": 3},
            {"date": "2026-11-29", "weekday": 0, "contributionCount": 8},
            {"date": "2026-11-30", "weekday": 1, "contributionCount": 0},
        ]
        cur, lng, l_start, l_end = ga.compute_streaks(days)
        self.assertEqual((cur, lng, l_start, l_end), (3, 3, "2026-11-27", "2026-11-29"))

    def test_renderers_produce_valid_xml_without_secrets(self):
        repos = [_make_repo("inventory-management-system", commits=102, lang="TypeScript", lang_bytes=5000)]
        user = _make_user_payload(repos)["data"]["user"]
        metrics = ga.compute_metrics(user, now_utc=datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc))
        fake_secret = "gho_SuperSecretTokenValue123456"
        for svg in (
            ga.render_telemetry_svg(metrics),
            ga.render_collaboration_radar_svg(metrics),
            ga.render_streak_svg(metrics),
            ga.render_insights_svg(metrics),
            ga.render_repositories_svg(metrics),
        ):
            ga.validate_svg_safe(svg, forbidden_tokens=(fake_secret,))
            ET.fromstring(svg)
            self.assertNotIn("CANOPIQ", svg)

    def test_secret_leak_rejected(self):
        with self.assertRaises(ValueError):
            ga.validate_svg_safe("<svg><text>gho_abc1234567890</text></svg>")
        with self.assertRaises(ValueError):
            ga.validate_svg_safe("<svg><script>alert(1)</script></svg>")

    def test_atomic_write_and_soft_fail_preserve_existing_svgs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            target = tmp_dir / "analytics-telemetry.svg"
            original = "<svg><text>previous</text></svg>"
            target.write_text(original, encoding="utf-8")

            self.assertFalse(ga.atomic_write_text(target, original))

            def failing_resolve():
                raise ga.AnalyticsFetchError("Simulated outage")

            with mock.patch.object(ga, "resolve_token", side_effect=failing_resolve):
                rc_soft = ga.run_generation(assets_dir=tmp_dir, soft_fail=True)
                rc_strict = ga.run_generation(assets_dir=tmp_dir, soft_fail=False)

            self.assertEqual(rc_soft, 0)
            self.assertEqual(rc_strict, 1)
            self.assertEqual(target.read_text(encoding="utf-8"), original)

    def test_retry_on_rate_limit_then_success(self):
        body = _make_user_payload([_make_repo("ecommerce-platform", commits=1)])
        calls = {"n": 0}

        def flaky_opener(req, timeout=20):
            calls["n"] += 1
            if calls["n"] == 1:
                raise urllib.error.HTTPError(
                    req.full_url, 429, "Too Many Requests", {"Retry-After": "0"}, io.BytesIO(b"")
                )
            return FakeResponse(body)

        user = ga.fetch_user_with_pagination("tok", "arudkumaran19", opener=flaky_opener, sleep_fn=lambda _: None)
        self.assertEqual(calls["n"], 2)
        self.assertEqual(user["repositories"]["nodes"][0]["name"], "ecommerce-platform")


if __name__ == "__main__":
    unittest.main()
