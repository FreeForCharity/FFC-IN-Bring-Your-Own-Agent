import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone
from tools.handoff import validate

NOW = datetime(2026, 12, 31, 4, tzinfo=timezone.utc)
REPO = "FreeForCharity/FFC-EX-makeacalendarinvite.org"


def envelope():
    return dict(version=1, mode="synthetic", repo=REPO, issue=900001, login="demo-claude",
                agent="Claude", role="worker", stage="candidate", observed_at=NOW.isoformat(),
                claim_comment_id=None, pr_number=None, head_sha=None, checks="not-run",
                next="verify-source")


class HandoffTests(unittest.TestCase):
    def test_candidate_is_never_authority(self):
        result = validate(envelope(), NOW)
        self.assertEqual(result["status"], "handoff-only")
        self.assertFalse(result["may_write"])
        self.assertTrue(result["requires_source_reread"])
        self.assertNotIn("issue_url", result)

    def test_live_envelope_links_are_derived_not_asserted(self):
        p = envelope()
        p.update(mode="live-observed", issue=60, stage="pr-open", claim_comment_id=123,
                 pr_number=321, head_sha="a"*40, checks="pass", next="independent-human-review")
        result = validate(p, NOW)
        self.assertEqual(result["pr_url"], f"https://github.com/{REPO}/pull/321")
        self.assertEqual(result["claim_url"], f"https://github.com/{REPO}/issues/60#issuecomment-123")
        self.assertFalse(result["may_write"])

    def test_partner_cannot_claim(self):
        p = envelope()
        p.update(role="read-only-partner", stage="claim-observed", claim_comment_id=42)
        self.assertEqual(validate(p, NOW)["reason"], "partner-cannot-claim-or-submit")

    def test_pr_without_review_head_or_claim_fails(self):
        p = envelope()
        p.update(stage="pr-open", claim_comment_id=123, pr_number=321,
                 head_sha="a"*40, checks="pass", next="independent-human-review")
        for key, value in (("claim_comment_id", None), ("head_sha", None),
                           ("next", "verify-source"), ("pr_number", None)):
            q = dict(p); q[key] = value
            self.assertEqual(validate(q, NOW)["status"], "stop", key)

    def test_local_test_requires_head_and_real_check_status(self):
        p = envelope(); p["stage"] = "local-tested"
        self.assertEqual(validate(p, NOW)["status"], "stop")
        p.update(head_sha="b"*40, checks="fail", role="read-only-partner", next="review-local-diff")
        self.assertEqual(validate(p, NOW)["status"], "handoff-only")

    def test_report_ready_does_not_require_pr(self):
        p = envelope(); p.update(stage="report-ready", next="review-report")
        self.assertEqual(validate(p, NOW)["status"], "handoff-only")

    def test_invalid_types_refs_and_extra_fields(self):
        for key, value in (("repo", "FreeForCharity/.."), ("issue", True), ("login", "a@example.com"),
                           ("agent", "Unknown"), ("stage", []), ("next", "run shell"), ("version", True),
                           ("token", "private-value"), ("claim_comment_id", -1)):
            p = envelope(); p[key] = value
            result = validate(p, NOW)
            self.assertEqual(result["status"], "stop", key)
            self.assertNotIn("private-value", str(result))

    def test_stale_packets_never_gain_authority(self):
        p = envelope(); p["observed_at"] = "2026-12-30T04:00:00Z"
        result = validate(p, NOW)
        self.assertTrue(result["evidence_stale"])
        self.assertFalse(result["may_write"])
        p["observed_at"] = "2026-12-31T04:00:01Z"
        self.assertEqual(validate(p, NOW)["status"], "stop")

    def test_cli_duplicate_keys_and_oversized_input(self):
        script = Path(__file__).resolve().parents[1] / "tools/handoff.py"
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "packet.json"
            for raw in ('{"version":1,"version":1}', " " * 8193):
                f.write_text(raw)
                r = subprocess.run([sys.executable, str(script), str(f)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 2)
                self.assertEqual(json.loads(r.stdout)["status"], "stop")

    def test_cli_same_format_across_two_processes(self):
        script = Path(__file__).resolve().parents[1] / "tools/handoff.py"
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "packet.json"; f.write_text(json.dumps(envelope()))
            args = [sys.executable, str(script), str(f), "--now", NOW.isoformat()]
            one = subprocess.run(args, check=True, capture_output=True, text=True)
            two = subprocess.run(args, check=True, capture_output=True, text=True)
            self.assertEqual(one.stdout, two.stdout)
            self.assertEqual(json.loads(two.stdout)["status"], "handoff-only")


if __name__ == "__main__":
    unittest.main()
