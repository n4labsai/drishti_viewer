#!/usr/bin/env python3
"""Unit tests for bench RSS method selection and ambient-cgroup guards."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "compare_viewers",
    Path(__file__).resolve().parent / "compare_viewers.py",
)
CV = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(CV)


class RssMethodTests(unittest.TestCase):
    def test_fresh_child_cgroup_is_required_for_memory_peak(self) -> None:
        self.assertEqual(
            CV.choose_rss_method(created_child=True, peak_writable=True),
            "cgroup-child-peak",
        )
        self.assertEqual(
            CV.choose_rss_method(created_child=False, peak_writable=True),
            "wait4+vmhwm",
        )
        self.assertEqual(
            CV.choose_rss_method(created_child=True, peak_writable=False),
            "wait4+vmhwm",
        )

    def test_force_process_ignores_cgroup(self) -> None:
        self.assertEqual(
            CV.choose_rss_method(created_child=True, peak_writable=True, force_process=True),
            "wait4+vmhwm",
        )

    def test_repeated_rss_across_tools_is_suspect(self) -> None:
        self.assertTrue(CV.rss_table_suspect([414.93, 414.93, 414.93, 414.93], 800.0))
        self.assertFalse(CV.rss_table_suspect([6.37, 54.45, 15.52, 17.77], 800.0))

    def test_rss_above_parent_baseline_is_suspect(self) -> None:
        self.assertTrue(CV.rss_table_suspect([6.2, 414.93], 200.0))
        self.assertFalse(CV.rss_table_suspect([6.2, 15.5], 200.0))

    def test_ambient_drishti_bench_dir_is_not_trusted_by_name(self) -> None:
        self.assertFalse(hasattr(CV, "cgroup_dir"))
        method = CV.choose_rss_method(created_child=False, peak_writable=True)
        self.assertEqual(method, "wait4+vmhwm")


if __name__ == "__main__":
    unittest.main()
