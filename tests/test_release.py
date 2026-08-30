"""Automated checks for the sanitized Paper 2 data release."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from reproduce_results import summarize  # noqa: E402
from validate_release import scan_release, validate  # noqa: E402


class ReleaseTests(unittest.TestCase):
    def test_complete_validation(self) -> None:
        validate()

    def test_summary_counts(self) -> None:
        summary = summarize()
        self.assertEqual(summary["optimization"]["rows"], 213)
        self.assertEqual(summary["flutter"]["common_screen_rows"], 92)
        self.assertEqual(summary["flutter"]["strict_pass_rows"], 92)
        self.assertEqual(summary["flutter"]["harmonized_pointwise_value_count"], 48100)

    def test_no_private_or_operational_strings(self) -> None:
        self.assertEqual(scan_release(), [])


if __name__ == "__main__":
    unittest.main()
