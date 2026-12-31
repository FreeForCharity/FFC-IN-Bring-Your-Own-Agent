"""Synthetic two-worker rehearsal using independent planner CLI processes.

No credentials, GitHub calls, model calls, claims, or writes outside a temp directory.
Claude/Codex are role labels for simulated workers, not live model invocations.
"""
import copy
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PRACTICE = "FreeForCharity/FFC-EX-makeacalendarinvite.org"
FIRST, SECOND = 900001, 900002  # synthetic IDs, never use in GitHub
PLAN_CLOCK = "2026-12-31T04:00:00Z"
CLAIM_CLOCK = "2026-12-31T04:00:10Z"
REREAD_CLOCK = "2026-12-31T04:01:20Z"
SECOND_CLAIM = "2026-12-31T04:01:25Z"
SECOND_REREAD = "2026-12-31T04:02:30Z"


def task(number, checked_at):
    return dict(repo=PRACTICE, number=number, public=True, state="open",
                checked_at=checked_at, created_at="2026-12-29T03:00:00Z",
                labels=["agent-welcome"], assigned=False, linked_open_pr=False,
                linked_prs_checked_at=checked_at,
                scope_verified=True, claim_scan_complete=True, claim_events=[])


def facts(checked_at=PLAN_CLOCK):
    return dict(version=1, stop_requested=False, limit_reached=False, stop_at="2026-12-31T05:00:00Z",
                home_status="none", home_checked_at=checked_at, review_checked_at=checked_at,
                review_waiting_since=[], outside_open_pr_count=0, outside_live_claim_count=0,
                preferred_kinds=[], allow_other_kinds=True,
                tasks=[task(FIRST, checked_at), task(SECOND, checked_at)])


def claim(cid, login, agent, at):
    return dict(id=cid, author=login, agent=agent, at=at, kind="CLAIM")


def run_cli(folder, name, data, now, verify=None):
    """Run the exact public entry point in a separate Python process."""
    path = folder / f"{name}.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    planner = Path(__file__).resolve().with_name("plan_task.py")
    args = [sys.executable, str(planner), str(path), "--now", now]
    if verify:
        args += ["--verify-claim", *map(str, verify)]
    result = subprocess.run(args, check=True, capture_output=True, text=True, timeout=10)
    return json.loads(result.stdout)


def rehearse():
    """Return deterministic scenario results; all events are fictitious."""
    result = {}
    with tempfile.TemporaryDirectory(prefix="byoa-rehearsal-") as temp:
        folder = Path(temp)
        same_list = facts()
        # Both CLI processes start from the same unclaimed snapshot.
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(run_cli, folder, name, same_list, PLAN_CLOCK)
                       for name in ("claude-plan", "codex-plan")]
            claude, codex = [future.result() for future in futures]
        result["both_discover_same_first"] = (
            claude["status"] == codex["status"] == "candidate"
            and claude["number"] == codex["number"] == FIRST
        )

        # Simulated server assigns order; deliberately give both the same timestamp.
        reread = facts(REREAD_CLOCK)
        reread["outside_live_claim_count"] = 1
        reread["tasks"][0]["claim_events"] = [
            claim(1002, "demo-codex", "Codex", CLAIM_CLOCK),
            claim(1001, "demo-claude", "Claude", CLAIM_CLOCK),
        ]
        reread["tasks"][0]["labels"].append("claimed")
        winner = run_cli(folder, "claude-verify", reread, REREAD_CLOCK,
                         (PRACTICE, FIRST, "demo-claude", "Claude", 1001))
        loser = run_cli(folder, "codex-verify", reread, REREAD_CLOCK,
                        (PRACTICE, FIRST, "demo-codex", "Codex", 1002))
        result["only_first_claim_wins"] = (
            winner["status"] == "claim-verified" and loser["status"] == "stop"
        )

        # Simulated loser releases its own claim, never the winner's.
        next_read = copy.deepcopy(reread)
        next_read["outside_live_claim_count"] = 0
        next_read["tasks"][0]["claim_events"].append(
            {"id": 1003, "author": "demo-codex", "at": REREAD_CLOCK, "kind": "RELEASE"})
        next_choice = run_cli(folder, "codex-next", next_read, REREAD_CLOCK)
        result["loser_selects_second"] = (
            next_choice["status"] == "candidate" and next_choice["number"] == SECOND
        )
        second = copy.deepcopy(next_read)
        second["home_checked_at"] = second["review_checked_at"] = SECOND_REREAD
        second["outside_live_claim_count"] = 1
        for item in second["tasks"]:
            item["checked_at"] = item["linked_prs_checked_at"] = SECOND_REREAD
        second["tasks"][1]["claim_events"] = [claim(1004, "demo-codex", "Codex", SECOND_CLAIM)]
        second_winner = run_cli(folder, "codex-second-verify", second, SECOND_REREAD,
                                (PRACTICE, SECOND, "demo-codex", "Codex", 1004))
        result["second_claim_verified_separately"] = (
            second_winner["status"] == "claim-verified" and second_winner["number"] != winner["number"]
        )

        # Same GitHub principal means one contribution, even with two agent names.
        same_account = facts(REREAD_CLOCK)
        same_account["outside_live_claim_count"] = 1
        result["shared_login_serializes"] = run_cli(folder, "shared-account", same_account, REREAD_CLOCK)["status"] == "stop"
        ambiguous = copy.deepcopy(reread)
        ambiguous["tasks"][0]["claim_events"][0]["author"] = "demo-claude"
        result["same_login_collision_stops"] = run_cli(folder, "same-login-collision", ambiguous, REREAD_CLOCK,
            (PRACTICE, FIRST, "demo-claude", "Claude", 1001))["status"] == "stop"

        # Runtime guardrails preempt a second claim and must never be bypassed.
        for name, key, value in [
            ("urgent_home_stops", "home_status", "urgent"),
            ("review_queue_pauses", "review_waiting_since", [REREAD_CLOCK] * 6),
            ("allowance_limit_stops", "limit_reached", True),
            ("human_stop_stops", "stop_requested", True),
            ("open_pr_stops", "outside_open_pr_count", 1),
            ("expired_window_stops", "stop_at", REREAD_CLOCK),
        ]:
            sample = facts(REREAD_CLOCK)
            sample[key] = value
            result[name] = run_cli(folder, name, sample, REREAD_CLOCK)["status"] == "stop"
    return {"mode": "synthetic-no-live-models-or-github", "scenarios": result,
            "passed": all(result.values()), "scenario_count": len(result)}


def main():
    report = rehearse()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
