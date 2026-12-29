"""Regression tests for safe job read-modify-write updates."""
import argparse
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import job as job_cli  # noqa: E402


def args():
    return argparse.Namespace(
        job_id="job-123", expect_status=None, status="done", stage="done",
        note=None, event=None, error=None, result=None)


class TestUpdateReadGuard(unittest.TestCase):
    def test_api_error_payload_never_reaches_kv_put(self):
        with patch.object(job_cli, "api_get", return_value={"error": "HTTP 503"}), \
             patch.object(job_cli, "kv_put") as put:
            self.assertEqual(job_cli.cmd_update(args()), 1)
            put.assert_not_called()

    def test_wrong_or_partial_document_never_reaches_kv_put(self):
        bad_docs = [
            {"job_id": "other", "direction": "方向", "status": "queued"},
            {"job_id": "job-123", "direction": "", "status": "queued"},
            {"job_id": "job-123", "direction": "方向"},
        ]
        for doc in bad_docs:
            with self.subTest(doc=doc), \
                 patch.object(job_cli, "api_get", return_value=doc), \
                 patch.object(job_cli, "kv_put") as put:
                self.assertEqual(job_cli.cmd_update(args()), 1)
                put.assert_not_called()

    def test_not_found_remains_a_safe_refusal(self):
        with patch.object(job_cli, "api_get",
                          return_value={"error": "没有这个任务"}), \
             patch.object(job_cli, "kv_put") as put:
            self.assertEqual(job_cli.cmd_update(args()), 1)
            put.assert_not_called()


if __name__ == "__main__":
    unittest.main()
