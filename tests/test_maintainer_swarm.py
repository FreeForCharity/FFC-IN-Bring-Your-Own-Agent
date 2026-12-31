import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from datetime import datetime, timezone
from tools.maintainer_swarm import plan

R = "FreeForCharity/FFC-EX-makeacalendarinvite.org"
T = "2026-12-31T12:00:00Z"
LATER = "2026-12-31T12:01:30Z"
NOW = datetime.fromisoformat(LATER.replace("Z", "+00:00"))


def fixture():
    tasks = [dict(repo=R, number=i, public=True, scope_verified=True, state="open",
                  checked_at=LATER, pr_checked_at=LATER, open_pr=False, assigned=False,
                  labels=[], created_at="2026-12-30T00:00:00Z",
                  comments_complete=True, comment_count=0, comments=[]) for i in (1, 2, 3)]
    return dict(version=1, operator_verified=True, inventory_complete=True,
                checked_at=LATER, stop_requested=False, included_only_verified=True,
                limit_reached=False, home_status="none", home_checked_at=LATER,
                review_checked_at=LATER, review_waiting_since=[],
                stop_at="2026-12-31T13:00:00Z", login="demo-owner",
                roster={"claude-work":"r1", "codex-dotty":"r2"}, parallel_cap=2,
                approved_scope=[dict(repo=R, number=i) for i in (1, 2, 3)], tasks=tasks)


def claim(slot, run, issue):
    return f"CLAIM: {slot} agent/{slot}/issue-{issue}-{run} {T}"


def add(s, issue, cid, body, login="demo-owner", at=T):
    task = s["tasks"][issue-1]
    task["comments"].append(dict(id=cid, body=body, user={"login":login}, created_at=at, updated_at=at))
    task["comment_count"] += 1


class SwarmTests(unittest.TestCase):
    def call(self, s, who="claude-work", run="r1", verify=None):
        return plan(s, NOW, who, run, verify)
    def test_two_workers_same_login(self):
        s = fixture()
        self.assertEqual(self.call(s)["number"], 1)
        self.assertEqual(self.call(s,"codex-dotty","r2")["number"], 1)
        add(s,1,101,claim("claude-work","r1",1))
        self.assertEqual(self.call(s,verify=(R,1,101))["status"],"claim-verified")
        self.assertEqual(self.call(s,"codex-dotty","r2")["number"], 2)
        add(s,2,102,claim("codex-dotty","r2",2))
        b = self.call(s,"codex-dotty","r2",(R,2,102))
        self.assertEqual(b["status"],"claim-verified")
        self.assertEqual(b["branch"],"agent/codex-dotty/issue-2-r2")
        self.assertFalse(b["may_write"])
    def test_race_and_targeted_release(self):
        s = fixture()
        add(s,1,102,claim("codex-dotty","r2",1))
        add(s,1,101,claim("claude-work","r1",1))
        lose = self.call(s,"codex-dotty","r2",(R,1,102))
        self.assertEqual(lose["release"],"RELEASE: codex-dotty 102 lost the claim")
        add(s,1,103,lose["release"],at="2026-12-31T12:00:15Z")
        self.assertEqual(self.call(s,verify=(R,1,101))["status"],"claim-verified")
        self.assertEqual(self.call(s,"codex-dotty","r2")["number"],2)
    def test_wrong_release(self):
        s = fixture()
        add(s,1,101,claim("claude-work","r1",1))
        add(s,1,102,"RELEASE: codex-dotty 101 lost the claim")
        self.assertEqual(self.call(s)["status"],"stop")
    def test_duplicate_slot(self):
        s = fixture()
        add(s,1,101,claim("claude-work","r1",1))
        add(s,2,102,claim("claude-work","r1",2))
        self.assertEqual(self.call(s)["status"],"stop")
    def test_old_run(self):
        s = fixture()
        add(s,1,101,claim("claude-work","old",1))
        self.assertEqual(self.call(s)["reason"],"stale-or-unregistered-active-lease")
    def test_bare_release(self):
        s = fixture()
        add(s,1,101,claim("claude-work","r1",1))
        add(s,1,102,"RELEASE")
        self.assertEqual(self.call(s)["status"],"stop")
    def test_unexpected_principal(self):
        s = fixture()
        add(s,1,101,claim("claude-work","r1",1),login="other")
        self.assertEqual(self.call(s)["status"],"stop")
    def test_cap(self):
        s = fixture()
        s["parallel_cap"] = 1
        add(s,1,101,claim("claude-work","r1",1))
        self.assertEqual(self.call(s,"codex-dotty","r2")["reason"],"aggregate-cap-reached")
    def test_pr_binding(self):
        s = fixture()
        add(s,1,101,claim("claude-work","r1",1))
        t = s["tasks"][0]
        t.update(open_pr=True,pr_owner=dict(login="demo-owner",slot="claude-work",run="r1",
                 branch="agent/claude-work/issue-1-r1"))
        self.assertEqual(self.call(s,"codex-dotty","r2")["number"],2)
        self.assertEqual(self.call(s,verify=(R,1,101))["reason"],"post-claim-task-no-longer-eligible")
        t["pr_owner"]["branch"] = "wrong"
        self.assertEqual(self.call(s,"codex-dotty","r2")["reason"],"pr-ownership-unverified")
    def test_reread(self):
        s = fixture()
        add(s,1,101,claim("claude-work","r1",1))
        s["tasks"][0]["pr_checked_at"] = T
        self.assertEqual(self.call(s,verify=(R,1,101))["reason"],"one-minute-reread-required")
    def test_scope_missing(self):
        s = fixture()
        s["tasks"].pop()
        self.assertEqual(self.call(s)["reason"],"scope-inventory-mismatch")
    def test_gates(self):
        for k,v in (("operator_verified",False),("inventory_complete",None),("included_only_verified",False),
                    ("home_status","urgent"),("stop_requested",True),("limit_reached",True),
                    ("review_waiting_since",[T]*6),("checked_at","2026-12-30T00:00:00Z")):
            with self.subTest(k=k):
                s=fixture(); s[k]=v
                self.assertEqual(self.call(s)["status"],"stop")
    def test_incomplete_comments(self):
        s=fixture(); s["tasks"][0]["comment_count"]=1
        self.assertEqual(self.call(s)["status"],"stop")
    def test_independent_cli_processes(self):
        s = fixture()
        planner = Path(__file__).resolve().parents[1] / "tools" / "maintainer_swarm.py"
        with tempfile.TemporaryDirectory() as td:
            snapshot = Path(td) / "snapshot.json"
            def run(slot, run, verify=None):
                snapshot.write_text(json.dumps(s), encoding="utf-8")
                cmd = [sys.executable,str(planner),str(snapshot),slot,run,"--now",LATER]
                if verify:
                    cmd += ["--verify",R,str(verify[0]),str(verify[1])]
                return json.loads(subprocess.check_output(cmd,text=True,timeout=10))
            self.assertEqual(run("claude-work","r1")["number"],1)
            add(s,1,101,claim("claude-work","r1",1))
            self.assertEqual(run("codex-dotty","r2")["number"],2)
            add(s,2,102,claim("codex-dotty","r2",2))
            self.assertEqual(run("claude-work","r1",(1,101))["status"],"claim-verified")
            self.assertEqual(run("codex-dotty","r2",(2,102))["status"],"claim-verified")
    def test_existing_claim_comment_shape(self):
        s=fixture()
        proposal=self.call(s)
        self.assertEqual(proposal["claim"],"CLAIM: claude-work agent/claude-work/issue-1-r1 2026-12-31T12:01:30+00:00")
    def test_heartbeat_keeps_claim_live(self):
        s=fixture()
        add(s,1,101,claim("claude-work","r1",1),at="2026-12-29T11:00:00Z")
        add(s,1,102,"CONTINUE: claude-work 101",at="2026-12-30T11:00:00Z")
        self.assertEqual(self.call(s,"codex-dotty","r2")["number"],2)
        s["tasks"][0]["comments"].pop()
        s["tasks"][0]["comment_count"]-=1
        self.assertEqual(self.call(s,"codex-dotty","r2")["number"],1)
    def test_expired_heartbeat_stops(self):
        s=fixture()
        add(s,1,101,claim("claude-work","r1",1),at="2026-12-28T11:00:00Z")
        add(s,1,102,"CONTINUE: claude-work 101",at="2026-12-31T11:00:00Z")
        self.assertEqual(self.call(s)["status"],"stop")
    def test_edited_claim_stops(self):
        s=fixture()
        add(s,1,101,claim("claude-work","r1",1))
        s["tasks"][0]["comments"][0]["updated_at"]=LATER
        self.assertEqual(self.call(s)["status"],"stop")
    def test_release_handoff(self):
        s=fixture()
        add(s,1,101,claim("claude-work","r1",1))
        add(s,1,102,"RELEASE: claude-work 101 "+T+"\nTried: test\nFailed: none\nNext: review",at="2026-12-31T12:00:15Z")
        self.assertEqual(self.call(s,"codex-dotty","r2")["number"],1)
        s["tasks"][0]["comments"][1]["body"]="RELEASE: claude-work 101 "+T
        self.assertEqual(self.call(s)["status"],"stop")
    def test_unknown_or_mixed_protocol_stops(self):
        for body in ("SWARM-CLAIM: claude-work r1","CLAIM: demo-owner with Claude, "+T,
                     "CLAIM: claude-work agent/claude-work/issue-2-r1 "+T):
            with self.subTest(body=body):
                s=fixture();add(s,1,101,body);self.assertEqual(self.call(s)["status"],"stop")
    def test_reserved_owner_and_needs_clarke(self):
        s=fixture();s["tasks"][0]["labels"]=["agent:claude-work"];s["tasks"][1]["labels"]=["needs:clarke"]
        self.assertEqual(self.call(s,"codex-dotty","r2")["number"],3)
        self.assertEqual(self.call(s)["number"],1)
        s["tasks"][0]["labels"].append("agent:codex-dotty")
        self.assertEqual(self.call(s)["reason"],"ambiguous-owner-label")
    def test_unknown_roster(self):
        self.assertEqual(self.call(fixture(),"codex-dotty","wrong")["status"],"stop")


if __name__ == "__main__":
    unittest.main()
