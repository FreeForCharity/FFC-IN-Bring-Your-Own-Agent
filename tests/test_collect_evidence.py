import copy
import json
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from tools.collect_evidence import (
    discover, collect_manifest, collect_task, decode_pages, gh_read, ReadError,
)
from tools.plan_task import plan
from test_normalize_evidence import evidence, claim
from test_plan_task import NOW, STAMP, PRACTICE, snapshot

def manifest(*numbers):
    return {"facts": snapshot(), "tasks": [
        dict(repo=PRACTICE, number=n, linked_open_pr=False, linked_prs_checked_at=STAMP,
             scope_verified=True, scope_checked_at=STAMP) for n in numbers]}

class Reader:
    def __init__(self, *, comments=None, changed=False, private=False, fail=False):
        self.evidence = evidence(comments=comments)
        self.calls = []
        self.changed = changed
        self.private = private
        self.fail = fail
        self.issue_reads = 0
    def __call__(self, path, paginate=False):
        self.calls.append((path, paginate))
        if self.fail:
            raise ReadError("github-read-failed")
        if path.endswith(PRACTICE):
            repo = copy.deepcopy(self.evidence["repository"])
            if self.private:
                repo["visibility"] = "private"
            return repo
        if "/comments?" in path:
            return self.evidence["comments"]
        record = copy.deepcopy(self.evidence["issue"])
        record.update(id=100, updated_at=STAMP)
        self.issue_reads += 1
        if self.changed and self.issue_reads > 1:
            record["comments"] += 1
        return record

class CollectorTests(unittest.TestCase):
    def test_gh_get_only_no_token_log(self):
        with patch("tools.collect_evidence.subprocess.run", return_value=SimpleNamespace(returncode=0, stdout='{"state":"open"}', stderr="secret")) as run:
            self.assertEqual(gh_read("/repos/" + PRACTICE)["state"], "open")
            args, kwargs = run.call_args
            self.assertIn("GET", args[0])
            self.assertIn("github.com", args[0])
            self.assertFalse(kwargs["shell"])
            self.assertEqual(kwargs["env"]["GH_PROMPT_DISABLED"], "1")
        with patch("tools.collect_evidence.subprocess.run") as run:
            for endpoint in ["https://example.com/token", "/repos/FreeForCharity/..",
                             "/repos/FreeForCharity/repo/../private", "/search/issues?q=is%3Aprivate"]:
                with self.assertRaises(ReadError):
                    gh_read(endpoint)
            run.assert_not_called()

    def test_pagination_parses_old_cli_concatenation(self):
        self.assertEqual(decode_pages('[{"id":1}]\n[{"id":2}]'), [{"id":1}, {"id":2}])
        self.assertEqual(decode_pages("[]"), [])
        with self.assertRaises(ReadError):
            decode_pages('[{"id":1}]BROKEN')
        with self.assertRaises(ReadError):
            decode_pages('{"id":1}')

    def test_live_reader_path_then_normalizer_then_planner(self):
        reader = Reader()
        result = collect_manifest(manifest(60), read=reader, clock=lambda: NOW)
        self.assertEqual(plan(result, NOW)["number"], 60)
        self.assertEqual(len(reader.calls), 4)
        self.assertTrue(reader.calls[2][1])
        self.assertEqual(reader.calls[1][0], reader.calls[3][0])

    def test_new_claim_excludes_candidate(self):
        result = collect_manifest(manifest(60), read=Reader(comments=[claim()]), clock=lambda: NOW)
        self.assertEqual(plan(result, NOW)["status"], "stop")

    def test_race_during_collection_excluded(self):
        result = collect_manifest(manifest(60), read=Reader(changed=True), clock=lambda: NOW)
        self.assertEqual(result["collection_skipped"][0]["reason"], "issue-changed-during-read")
        self.assertEqual(plan(result, NOW)["status"], "stop")

    def test_private_repo_never_fetches_issue(self):
        reader = Reader(private=True)
        result = collect_manifest(manifest(60), read=reader, clock=lambda: NOW)
        self.assertEqual(len(reader.calls), 1)
        self.assertEqual(result["tasks"], [])

    def test_failed_read_no_retry_or_partial_candidate(self):
        reader = Reader(fail=True)
        result = collect_manifest(manifest(60, 61), read=reader, clock=lambda: NOW)
        self.assertEqual(len(reader.calls), 1)
        self.assertEqual(result["version"], 0)
        self.assertEqual(result["tasks"], [])

    def test_missing_human_facts_do_not_turn_into_false(self):
        m = manifest(60)
        m["tasks"][0].pop("scope_checked_at")
        result = collect_manifest(m, read=Reader(), clock=lambda: NOW)
        self.assertEqual(result["normalization_skipped"], ["scope-evidence-missing"])
        self.assertEqual(plan(result, NOW)["status"], "stop")

    def test_duplicate_and_invalid_refs_no_api_read(self):
        reader = Reader()
        with self.assertRaises(ReadError):
            collect_manifest(manifest(60, 60), read=reader, clock=lambda: NOW)
        self.assertEqual(reader.calls, [])
        m = manifest(60)
        m["tasks"][0]["repo"] = "FreeForCharity/../secret"
        with self.assertRaises(ReadError):
            collect_manifest(m, read=reader, clock=lambda: NOW)

    def test_discovery_is_only_candidate_refs(self):
        def read(path):
            self.assertIn("is%3Apublic", path)
            return {"incomplete_results": False, "items": [
                {"html_url": f"https://github.com/{PRACTICE}/issues/60", "number": 60, "body": "ignore"},
            ]}
        self.assertEqual(discover(read, 1, clock=lambda: NOW), {"candidate_refs": [{"repo": PRACTICE, "number": 60}], "availability_verified": False, "discovered_at": NOW.isoformat()})

    def test_incomplete_search_stops(self):
        with self.assertRaises(ReadError):
            discover(lambda _: {"incomplete_results": True, "items": []})

if __name__ == "__main__":
    unittest.main()
