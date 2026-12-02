"""Unit tests for scripts/generate_codebase_scorecard.py."""

from __future__ import annotations

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_analytics as ga  # noqa: E402
import generate_codebase_scorecard as cs  # noqa: E402


class CodebaseScorecardTests(unittest.TestCase):
    def test_analyze_repository_signals_detects_all_domains(self):
        repo = {
            "name": "CANOPIQ",
            "isPrivate": True,
            "languages": {"edges": [{"size": 5000, "node": {"name": "Java"}}, {"size": 3000, "node": {"name": "TypeScript"}}]},
        }
        blobs = [
            {"path": ".gitignore", "size": 100},
            {"path": ".github/workflows/ci.yml", "size": 500},
            {"path": "docker-compose.yml", "size": 400},
            {"path": "db/migration/V1__init.sql", "size": 800},
            {"path": "backend/src/test/java/AppTests.java", "size": 600},
            {"path": "frontend/src/App.tsx", "size": 700},
            {"path": "frontend/src/styles.css", "size": 300},
        ]
        sampled = {
            "db/migration/V1__init.sql": "CREATE TABLE users (id uuid); ALTER TABLE users ENABLE ROW LEVEL SECURITY; SELECT * FROM stock FOR UPDATE;",
            "backend/src/AuthService.java": "argon2 hash; @PreAuthorize('hasRole(\"ADMIN\")');",
            "frontend/src/App.tsx": '<button aria-label="Submit" className="md:flex">Go</button>',
        }

        sig = cs.analyze_repository_signals(repo, blobs, sampled)
        self.assertTrue(sig["is_private"])
        self.assertTrue(sig["has_tests"])
        self.assertTrue(sig["has_ci"])
        self.assertTrue(sig["has_strict_types"])
        self.assertTrue(sig["has_rls_rbac"])
        self.assertTrue(sig["has_crypto_auth"])
        self.assertTrue(sig["has_concurrency_lock"])
        self.assertTrue(sig["has_security_controls"])
        self.assertTrue(sig["has_clean_hygiene"])
        self.assertTrue(sig["has_migrations"])
        self.assertTrue(sig["has_docker"])
        self.assertTrue(sig["is_ui_repo"])
        self.assertTrue(sig["has_ui_engineering"])
        self.assertTrue(sig["has_a11y"])
        self.assertTrue(sig["has_responsive_val"])

    def test_aggregate_and_render_valid_svg_without_private_names(self):
        analyses = [
            {
                "is_private": True,
                "total_files": 50,
                "test_file_count": 10,
                "migration_file_count": 4,
                "ui_file_count": 12,
                "has_tests": True,
                "has_ci": True,
                "has_strict_types": True,
                "has_rls_rbac": True,
                "has_crypto_auth": True,
                "has_concurrency_lock": True,
                "has_security_controls": True,
                "has_clean_hygiene": True,
                "has_migrations": True,
                "has_docker": True,
                "has_adr_or_contract": True,
                "has_async_realtime": True,
                "has_architecture_signals": True,
                "is_ui_repo": True,
                "has_ui_engineering": True,
                "has_a11y": True,
                "has_responsive_val": True,
            },
            {
                "is_private": False,
                "total_files": 20,
                "test_file_count": 2,
                "migration_file_count": 0,
                "ui_file_count": 0,
                "has_tests": True,
                "has_ci": False,
                "has_strict_types": True,
                "has_rls_rbac": False,
                "has_crypto_auth": False,
                "has_concurrency_lock": False,
                "has_security_controls": False,
                "has_clean_hygiene": True,
                "has_migrations": False,
                "has_docker": False,
                "has_adr_or_contract": False,
                "has_async_realtime": True,
                "has_architecture_signals": False,
                "is_ui_repo": False,
                "has_ui_engineering": False,
                "has_a11y": False,
                "has_responsive_val": False,
            },
        ]
        metrics = cs.aggregate_codebase_metrics(
            analyses,
            auth_scope="PUBLIC + PRIVATE",
            now_utc=datetime(2026, 12, 2, 3, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(metrics["total_scanned"], 2)
        self.assertEqual(metrics["logic"]["pct"], 100)
        self.assertEqual(metrics["security"]["pct"], 50)
        self.assertEqual(metrics["uiux"]["ui_repos"], 1)
        self.assertEqual(metrics["uiux"]["pct"], 100)

        svg = cs.render_codebase_scorecard_svg(metrics)
        ga.validate_svg_safe(svg, forbidden_tokens=("ghp_FAKE_SECRET_12345",))
        ET.fromstring(svg)
        self.assertIn("2/2 tested (100%)", svg)
        self.assertIn("<polygon ", svg)
        self.assertIn("PUBLIC + PRIVATE", svg)

    def test_soft_fail_preserves_existing_svg(self):
        with tempfile.TemporaryDirectory() as tmp:
            assets_dir = Path(tmp)
            target = assets_dir / "analytics-codebase.svg"
            target.write_text("<svg>preserved</svg>", encoding="utf-8")

            with unittest.mock.patch.object(cs.ga, "resolve_token", side_effect=ga.AnalyticsFetchError("no token")):
                rc = cs.run_scorecard(assets_dir=assets_dir, soft_fail=True)
            self.assertEqual(rc, 0)
            self.assertEqual(target.read_text(encoding="utf-8"), "<svg>preserved</svg>")


if __name__ == "__main__":
    unittest.main()
