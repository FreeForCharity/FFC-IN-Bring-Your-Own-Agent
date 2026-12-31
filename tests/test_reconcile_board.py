import unittest
from tools.reconcile_board import reconcile
from test_plan_task import NOW, STAMP, PRACTICE


def source(*numbers):
    return {"candidate_refs": [{"repo": PRACTICE, "number": number} for number in numbers],
            "availability_verified": False, "discovered_at": STAMP}


def card(number=60, stage="ready", volunteer=True):
    return {"repo": PRACTICE.split("/")[1], "number": number,
            "url": f"https://github.com/{PRACTICE}/issues/{number}",
            "stage": stage, "forVolunteers": volunteer, "title": "Untrusted issue title"}


def board(*cards):
    return {"org": "FreeForCharity", "generated_at": "2026-12-31T03:15:00Z", "cards": list(cards)}


class BoardReconcileTests(unittest.TestCase):
    def test_intersection_is_only_a_shortlist(self):
        output = reconcile(board(card(60), card(61), card(62)), source(60, 61, 63), NOW)
        self.assertEqual([ref["number"] for ref in output["candidate_refs"]], [60, 61])
        self.assertEqual(output["omitted"][0]["reason"], "not-on-board")
        self.assertFalse(output["availability_verified"])
        self.assertNotIn("title", str(output))

    def test_stale_or_future_board_refused(self):
        for time in ["2026-12-31T02:44:59Z", "2026-12-31T04:00:01Z"]:
            b = board(card())
            b["generated_at"] = time
            self.assertEqual(reconcile(b, source(60), NOW)["status"], "stop")

    def test_stale_search_refused(self):
        s = source(60)
        s["discovered_at"] = "2026-12-31T03:54:59Z"
        self.assertEqual(reconcile(board(card()), s, NOW)["status"], "stop")

    def test_nonvolunteer_or_nonready_excluded(self):
        for c in [card(stage="claimed"), card(volunteer=False), card(volunteer=None)]:
            out = reconcile(board(c), source(60), NOW)
            self.assertEqual(out["omitted"][0]["reason"], "board-not-volunteer-ready")
            self.assertEqual(out["status"], "stop")

    def test_mismatch_and_pr_card_excluded(self):
        for url in ["https://github.com/Other/Repo/issues/60", f"https://github.com/{PRACTICE}/pull/60"]:
            c = card()
            c["url"] = url
            self.assertEqual(reconcile(board(c), source(60), NOW)["omitted"][0]["reason"], "board-reference-mismatch")

    def test_duplicate_board_or_search_conflict_excluded(self):
        out = reconcile(board(card(), card()), source(60), NOW)
        self.assertEqual(out["omitted"][0]["reason"], "ambiguous-board-card")
        self.assertEqual(reconcile(board(card()), source(60,60), NOW)["reason"], "duplicate-search-reference")

    def test_refuse_injected_ref_or_wrong_org(self):
        s = source(60)
        s["candidate_refs"][0]["repo"] = "Other/secret"
        self.assertEqual(reconcile(board(card()), s, NOW)["status"], "stop")
        b = board(card())
        b["org"] = "Other"
        self.assertEqual(reconcile(b, source(60), NOW)["status"], "stop")

if __name__ == "__main__":
    unittest.main()
