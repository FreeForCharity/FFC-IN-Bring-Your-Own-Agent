"""Read-only maintainer-swarm lease planner (experimental).

Input is a trusted operator's complete, freshly observed roster and issue/PR
evidence, not authorization. No API calls or writes. Agent/run labels are
coordination keys, not separate identities or proof of permissions.
"""
import argparse
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from .plan_task import fresh, timestamp, valid_repo, ISSUE_MAX_AGE
except ImportError:
    from plan_task import fresh, timestamp, valid_repo, ISSUE_MAX_AGE

SLOT = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
CLAIM = re.compile(r"SWARM-CLAIM: ([a-z0-9][a-z0-9-]{0,39}) ([a-z0-9][a-z0-9-]{0,39})")
RELEASE = re.compile(r"SWARM-RELEASE: ([a-z0-9][a-z0-9-]{0,39}) ([a-z0-9][a-z0-9-]{0,39}) ([1-9][0-9]*)")
LEASE = timedelta(hours=48)


def stop(reason, **fields):
    return {"status": "stop", "reason": reason, "may_write": False, **fields}


def key(item):
    if not valid_repo(item.get("repo")) or type(item.get("number")) is not int or item["number"] <= 0:
        raise ValueError("invalid-issue")
    return item["repo"].casefold(), item["number"]


def valid_slot(value):
    return isinstance(value, str) and SLOT.fullmatch(value) is not None


def read_claims(task, login, now):
    """Parse actual REST comments. Legacy claims block this separate lane."""
    if task.get("comments_complete") is not True or type(task.get("comment_count")) is not int:
        raise ValueError("comments-incomplete")
    comments = task.get("comments")
    if not isinstance(comments, list) or len(comments) != task["comment_count"]:
        raise ValueError("comments-incomplete")
    events, seen = [], set()
    for c in comments:
        cid = c.get("id")
        if type(cid) is not int or cid <= 0 or cid in seen or not isinstance(c.get("body"), str):
            raise ValueError("comment-invalid")
        seen.add(cid)
        body = c["body"].strip().splitlines()[0].strip() if c["body"].strip() else ""
        if re.match(r"^(CLAIM|RELEASE)\b", body, re.I):
            raise ValueError("legacy-claim-history-needs-operator")
        if not body.upper().startswith("SWARM-"):
            continue
        claim, release = CLAIM.fullmatch(body), RELEASE.fullmatch(body)
        if not claim and not release:
            raise ValueError("invalid-swarm-event")
        if not isinstance(c.get("user"), dict) or c["user"].get("login", "").casefold() != login.casefold():
            raise ValueError("unexpected-swarm-principal")
        created, updated = timestamp(c.get("created_at")), timestamp(c.get("updated_at"))
        if created > updated or updated > now:
            raise ValueError("invalid-swarm-time")
        groups = (claim or release).groups()
        events.append((updated, cid, groups[0], groups[1], int(groups[2]) if release else None))
    active = {}
    for at, cid, slot, run, target in sorted(events):
        if target is None:
            active[cid] = (at, cid, slot, run)
        else:
            # A release is valid only for exactly its own earlier claim.
            existing = active.get(target)
            if not existing or existing[2:] != (slot, run):
                raise ValueError("release-target-mismatch")
            del active[target]
    return sorted(event for event in active.values() if now - event[0] < LEASE or task.get("open_pr") is True)


def plan(snapshot, now, slot, run, verify=None):
    """Return a candidate or verified winning claim, never permission to write."""
    try:
        if (type(snapshot.get("version")) is not int or snapshot["version"] != 1 or snapshot.get("operator_verified") is not True
                or snapshot.get("inventory_complete") is not True
                or not fresh(snapshot.get("checked_at"), now, ISSUE_MAX_AGE)
                or snapshot.get("stop_requested") is not False
                or snapshot.get("included_only_verified") is not True
                or snapshot.get("limit_reached") is not False
                or snapshot.get("home_status") not in ("none", "clear")
                or not fresh(snapshot.get("home_checked_at"), now, ISSUE_MAX_AGE)
                or not fresh(snapshot.get("review_checked_at"), now, ISSUE_MAX_AGE)
                or timestamp(snapshot.get("stop_at")) <= now):
            return stop("operator-or-run-gate-unverified")
        login, roster = snapshot.get("login"), snapshot.get("roster")
        cap = snapshot.get("parallel_cap")
        if (not isinstance(login, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", login)
                or not isinstance(roster, dict) or not roster
                or any(not valid_slot(s) or not valid_slot(r) for s, r in roster.items())
                or len(set(roster.values())) != len(roster) or not valid_slot(slot) or not valid_slot(run)
                or roster.get(slot) != run
                or type(cap) is not int or not 1 <= cap <= len(roster)):
            return stop("invalid-or-unregistered-slot")
        waiting = snapshot.get("review_waiting_since")
        if not isinstance(waiting, list):
            return stop("review-queue-unverified")
        ages = [now - timestamp(t) for t in waiting]
        if len(ages) > 5 or any(age < timedelta(0) or age > timedelta(days=3) for age in ages):
            return stop("review-paused")
        approved = snapshot.get("approved_scope")
        tasks = snapshot.get("tasks")
        if not isinstance(approved, list) or not isinstance(tasks, list):
            return stop("scope-or-inventory-unverified")
        allowed = {key(t) for t in approved}
        if len(allowed) != len(approved) or {key(t) for t in tasks} != allowed or len(tasks) != len(allowed):
            return stop("scope-inventory-mismatch")
        claims_by_slot, busy, candidates, winners = {}, {}, [], {}
        for task in tasks:
            k = key(task)
            if (task.get("public") is not True or task.get("scope_verified") is not True
                    or not fresh(task.get("checked_at"), now, ISSUE_MAX_AGE)
                    or not fresh(task.get("pr_checked_at"), now, ISSUE_MAX_AGE)
                    or task.get("state") not in ("open", "closed")
                    or type(task.get("open_pr")) is not bool or type(task.get("assigned")) is not bool):
                return stop("task-evidence-unverified")
            labels = task.get("labels")
            if not isinstance(labels, list) or any(not isinstance(x, str) for x in labels):
                return stop("task-labels-unverified")
            if task.get("open_pr"):
                owner = task.get("pr_owner")
                if not isinstance(owner, dict) or owner.get("login", "").casefold() != login.casefold():
                    return stop("pr-ownership-unverified")
                s, r = owner.get("slot"), owner.get("run")
                if not valid_slot(s) or not valid_slot(r) or roster.get(s) != r or owner.get("branch") != branch(s, r, k[1]):
                    return stop("pr-ownership-unverified")
                if s in busy and busy[s] != k:
                    return stop("slot-has-multiple-issues")
                busy[s] = k
            events = read_claims(task, login, now)
            if events:
                winners[k] = events[0]
                for event in events:
                    s, r = event[2:]
                    if roster.get(s) != r:
                        return stop("stale-or-unregistered-active-lease")
                    claims_by_slot.setdefault(s, []).append((k, event))
                s, r = events[0][2:]
                if task["open_pr"] and (owner.get("slot"), owner.get("run")) != (s, r):
                    return stop("claim-pr-owner-mismatch")
                if s in busy and busy[s] != k:
                    return stop("slot-has-multiple-issues")
                busy[s] = k
            if (task["state"] == "open" and not events and not task["open_pr"] and not task["assigned"]
                    and not set(map(str.casefold, labels)).intersection({"blocked", "admin-only", "claimed"})):
                created = timestamp(task.get("created_at"))
                if created > now:
                    return stop("invalid-issue-time")
                candidates.append((created, k, task))
        if any(len(events) != 1 for events in claims_by_slot.values()):
            return stop("duplicate-agent-lease")
        if len(busy) > cap:
            return stop("aggregate-cap-exceeded")
        own = claims_by_slot.get(slot, [])
        if own:
            k, event = own[0]
            if winners[k] != event:
                task = next(t for t in tasks if key(t) == k)
                recheck = event[0] + timedelta(minutes=1)
                if now < recheck or any(timestamp(t) < recheck for t in (snapshot["checked_at"], task["checked_at"], task["pr_checked_at"])):
                    return stop("one-minute-reread-required")
                return stop("release-own-losing-claim-first", claim_id=event[1],
                            release=f"SWARM-RELEASE: {slot} {run} {event[1]}")
            if not verify:
                return stop("slot-already-has-claim")
            if (k != (verify[0].casefold(), verify[1]) or event[1] != verify[2]):
                return stop("claim-verification-mismatch")
            task = next(t for t in tasks if key(t) == k)
            if (task["state"] != "open" or task["open_pr"] or task["assigned"]
                    or set(map(str.casefold, task["labels"])).intersection({"blocked", "admin-only"})):
                return stop("post-claim-task-no-longer-eligible")
            recheck = event[0] + timedelta(minutes=1)
            if now < recheck or any(timestamp(t) < recheck for t in (snapshot["checked_at"],
                    task["checked_at"], task["pr_checked_at"], snapshot["home_checked_at"], snapshot["review_checked_at"])):
                return stop("one-minute-reread-required")
            return {"status": "claim-verified", "may_write": False, "repo": task["repo"],
                    "number": k[1], "claim_id": event[1], "branch": branch(slot, run, k[1])}
        if verify:
            return stop("claim-not-found")
        if slot in busy:
            return stop("slot-already-has-pr")
        if len(busy) >= cap:
            return stop("aggregate-cap-reached")
        if not candidates:
            return stop("no-eligible-task")
        _, k, task = min(candidates, key=lambda t: (t[0], t[1]))
        return {"status": "candidate", "may_write": False, "repo": task["repo"], "number": k[1],
                "claim": f"SWARM-CLAIM: {slot} {run}", "branch": branch(slot, run, k[1])}
    except (ValueError, TypeError, KeyError, AttributeError):
        return stop("malformed-or-ambiguous-evidence")


def branch(slot, run, number):
    return f"swarm/{slot}/{run}/issue-{number}"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot", type=Path)
    p.add_argument("slot")
    p.add_argument("run")
    p.add_argument("--verify", nargs=3, metavar=("REPO", "ISSUE", "COMMENT_ID"))
    p.add_argument("--now", help="Synthetic testing only")
    args = p.parse_args()
    try:
        data = json.loads(args.snapshot.read_text(encoding="utf-8"))
        now = timestamp(args.now) if args.now else datetime.now(timezone.utc)
        verify = (args.verify[0], int(args.verify[1]), int(args.verify[2])) if args.verify else None
        result = plan(data, now, args.slot, args.run, verify)
    except (ValueError, TypeError, OSError):
        result = stop("unreadable-input")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
