import copy
import unittest
from datetime import datetime, timezone
from tools.plan_task import plan, active_claim, verify_claim

NOW = datetime(2026, 12, 31, 4, 0, tzinfo=timezone.utc)
STAMP = "2026-12-31T03:59:00Z"
PRACTICE = "FreeForCharity/FFC-EX-makeacalendarinvite.org"


def task(repo=PRACTICE, number=60):
    return dict(repo=repo, number=number, public=True, state="open", checked_at=STAMP,
                created_at="2026-12-29T03:00:00Z", labels=["agent-welcome"], assigned=False,
                linked_open_pr=False, linked_prs_checked_at=STAMP, scope_verified=True, claim_scan_complete=True, claim_events=[])


def snapshot(*tasks):
    return dict(version=1, stop_requested=False, limit_reached=False, stop_at="2026-12-31T05:00:00Z",
                home_status="none", home_checked_at=STAMP, review_checked_at=STAMP,
                review_waiting_since=[], outside_open_pr_count=0, outside_live_claim_count=0,
                preferred_kinds=[], allow_other_kinds=True, tasks=list(tasks))


def event(identifier, author, agent, at=STAMP, kind="CLAIM", eligible_author=True):
    return dict(id=identifier, author=author, agent=agent, at=at, kind=kind, eligible_author=eligible_author)


class PlannerTests(unittest.TestCase):
    def test_two_agents_same_queue_deterministically_select(self):
        a, b = task(number=61), task()
        self.assertEqual(plan(snapshot(a, b), NOW)["number"], 60)
        self.assertEqual(plan(snapshot(b, a), NOW)["number"], 60)

    def test_collision_earliest_comment_wins(self):
        events = [event(2, "codex-user", "Codex"), event(1, "claude-user", "Claude")]
        self.assertEqual(active_claim(events, NOW, True)["agent"], "Claude")
        a = task()
        a["claim_events"] = events
        self.assertEqual(plan(snapshot(a, task(number=61)), NOW)["number"], 61)

    def test_same_login_collision_fails_closed(self):
        a = task()
        a["claim_events"] = [event(1, "owner", "Codex"), event(2, "owner", "Claude")]
        self.assertEqual(plan(snapshot(a), NOW)["status"], "stop")

    def test_non_owner_release_does_not_free_claim(self):
        a = task()
        a["claim_events"] = [event(1, "owner", "Codex"), event(2, "other", "", kind="RELEASE")]
        self.assertEqual(plan(snapshot(a), NOW)["status"], "stop")

    def test_owner_release_frees_claim(self):
        a = task()
        a["claim_events"] = [event(1, "owner", "Codex"), event(2, "owner", "", kind="RELEASE")]
        self.assertEqual(plan(snapshot(a), NOW)["status"], "candidate")

    def test_expired_claim_has_no_open_pr(self):
        a = task()
        a["claim_events"] = [event(1, "owner", "Codex", at="2026-12-29T03:59:00Z")]
        self.assertEqual(plan(snapshot(a), NOW)["status"], "candidate")
        a["linked_open_pr"] = True
        self.assertEqual(plan(snapshot(a), NOW)["status"], "stop")

    def test_stale_claim_label_still_excludes(self):
        a = task()
        a["labels"].append("claimed")
        self.assertEqual(plan(snapshot(a), NOW)["status"], "stop")

    def test_staging_requires_each_fact(self):
        a = task("FreeForCharity/FFC-EX-staging.example")
        a["site"] = dict(checked_at=STAMP, apex_and_www_not_github=True,
                         cname_absent_or_staging=True, preview_not_forwarding=True,
                         no_cutover_today=True, not_public_primary=True)
        self.assertEqual(plan(snapshot(a), NOW)["status"], "candidate")
        for key in a["site"]:
            if key == "checked_at":
                continue
            b = copy.deepcopy(a)
            b["site"][key] = None
            self.assertEqual(plan(snapshot(b), NOW)["status"], "stop", key)
        a["site"]["checked_at"] = "2026-12-30T01:00:00Z"
        self.assertEqual(plan(snapshot(a), NOW)["status"], "stop")

    def test_home_first_limit_and_queue_pause(self):
        a = snapshot(task())
        for key, value in [("home_status", "urgent"), ("limit_reached", True),
                           ("stop_requested", True), ("stop_at", STAMP),
                           ("outside_open_pr_count", 1), ("outside_live_claim_count", 1),
                           ("review_waiting_since", [STAMP] * 6),
                           ("review_waiting_since", ["2026-12-27T03:59:00Z"])]:
            b = copy.deepcopy(a)
            b[key] = value
            self.assertEqual(plan(b, NOW)["status"], "stop", key)

    def test_unknown_facts_fail_closed(self):
        for field in ["checked_at", "public", "labels", "assigned", "linked_open_pr",
                      "scope_verified", "claim_scan_complete", "claim_events", "linked_prs_checked_at"]:
            a = task()
            del a[field]
            self.assertEqual(plan(snapshot(a), NOW)["status"], "stop", field)
        for field in ["home_checked_at", "review_checked_at", "review_waiting_since",
                      "outside_open_pr_count", "outside_live_claim_count", "limit_reached"]:
            s = snapshot(task())
            del s[field]
            self.assertEqual(plan(s, NOW)["status"], "stop", field)

    def test_stale_evidence_blocks(self):
        a = task()
        a["checked_at"] = "2026-12-31T03:54:59Z"
        self.assertEqual(plan(snapshot(a), NOW)["status"], "stop")

    def test_duplicate_evidence_fail_closed(self):
        self.assertEqual(plan(snapshot(task(), task()), NOW)["reason"], "duplicate-task-evidence")

    def test_labels_case_insensitive_and_missing_agent_welcome(self):
        a = task()
        a["labels"] = ["AGENT-WELCOME"]
        self.assertEqual(plan(snapshot(a), NOW)["status"], "candidate")
        a["labels"] = ["help wanted"]
        self.assertEqual(plan(snapshot(a), NOW)["status"], "stop")

    def test_preferred_kind_before_age_and_fallback(self):
        a, b = task(), task(number=61)
        b["labels"].append("KIND:DOCS")
        s = snapshot(a, b)
        s["preferred_kinds"] = ["kind:docs"]
        s["allow_other_kinds"] = False
        self.assertEqual(plan(s, NOW)["number"], 61)
        s["tasks"] = [a]
        self.assertEqual(plan(s, NOW)["status"], "stop")
        s["allow_other_kinds"] = True
        self.assertEqual(plan(s, NOW)["number"], 60)

    def claimed_snapshot(self):
        a = task()
        a["claim_events"] = [event(1, "claude-user", "Claude", at="2026-12-31T03:57:00Z"),
                             event(2, "codex-user", "Codex", at="2026-12-31T03:57:01Z")]
        a["labels"].append("claimed")
        s = snapshot(a)
        s["outside_live_claim_count"] = 1
        return s

    def test_claim_reread_winner_and_loser(self):
        s = self.claimed_snapshot()
        self.assertEqual(verify_claim(s, NOW, PRACTICE, 60, "claude-user", "Claude", 1)["status"],
                         "claim-verified")
        self.assertEqual(verify_claim(s, NOW, PRACTICE, 60, "codex-user", "Codex", 2)["status"],
                         "stop")
        self.assertEqual(verify_claim(s, NOW, PRACTICE, 60, "claude-user", "Codex", 1)["status"],
                         "stop")

    def test_claim_reread_requires_fresh_observation_after_wait(self):
        s = self.claimed_snapshot()
        s["tasks"][0]["checked_at"] = "2026-12-31T03:57:30Z"
        self.assertEqual(verify_claim(s, NOW, PRACTICE, 60, "claude-user", "Claude", 1)["reason"],
                         "one-minute-reread-required")

    def test_claim_reread_rechecks_global_gates_and_task(self):
        s = self.claimed_snapshot()
        s["home_status"] = "urgent"
        self.assertEqual(verify_claim(s, NOW, PRACTICE, 60, "claude-user", "Claude", 1)["status"], "stop")
        s["home_status"] = "none"
        s["tasks"][0]["linked_open_pr"] = True
        self.assertEqual(verify_claim(s, NOW, PRACTICE, 60, "claude-user", "Claude", 1)["status"], "stop")

    def test_invalid_repo_dot_segments_fail_closed(self):
        for name in (".", ".."):
            self.assertEqual(plan(snapshot(task("FreeForCharity/" + name)), NOW)["status"], "stop")

    def test_stale_linked_pr_check_excludes_task(self):
        a = task()
        a["linked_prs_checked_at"] = "2026-12-31T03:54:59Z"
        self.assertEqual(plan(snapshot(a), NOW)["status"], "stop")

    def test_post_claim_requires_global_and_pr_reread(self):
        for field in ("home_checked_at", "review_checked_at", "linked_prs_checked_at"):
            s = self.claimed_snapshot()
            target = s["tasks"][0] if field == "linked_prs_checked_at" else s
            target[field] = "2026-12-31T03:57:30Z"
            self.assertEqual(verify_claim(s, NOW, PRACTICE, 60, "claude-user", "Claude", 1)["reason"],
                             "one-minute-reread-required", field)

    def test_post_claim_requires_site_reread(self):
        s = self.claimed_snapshot()
        a = s["tasks"][0]
        repo = "FreeForCharity/FFC-EX-staging.example"
        a["repo"] = repo
        a["site"] = dict(checked_at="2026-12-31T03:57:30Z", apex_and_www_not_github=True,
                         cname_absent_or_staging=True, preview_not_forwarding=True,
                         no_cutover_today=True, not_public_primary=True)
        self.assertEqual(verify_claim(s, NOW, repo, 60, "claude-user", "Claude", 1)["reason"],
                         "one-minute-reread-required")
        a["site"]["checked_at"] = STAMP
        self.assertEqual(verify_claim(s, NOW, repo, 60, "claude-user", "Claude", 1)["status"],
                         "claim-verified")

    def test_future_claim_timestamp_fail_closed(self):
        a = task()
        a["claim_events"] = [event(1, "owner", "Codex", at="2026-12-31T04:00:01Z")]
        self.assertEqual(plan(snapshot(a), NOW)["status"], "stop")


if __name__ == "__main__":
    unittest.main()
