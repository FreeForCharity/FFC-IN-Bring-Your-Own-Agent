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
CLAIM = re.compile(r"CLAIM: ([a-z0-9][a-z0-9-]{0,39}) (agent/[^ ]+) ([^ ]+)")
RELEASE = re.compile(r"RELEASE: ([a-z0-9][a-z0-9-]{0,39}) ([1-9][0-9]*) (.+)")
HEARTBEAT = re.compile(r"(CONTINUE|STUCK): ([a-z0-9][a-z0-9-]{0,39}) ([1-9][0-9]*)")
LEASE = timedelta(hours=48)


def stop(reason, **fields):
    return {"status": "stop", "reason": reason, "may_write": False, **fields}


def key(item):
    if not valid_repo(item.get("repo")) or type(item.get("number")) is not int or item["number"] <= 0:
        raise ValueError("invalid-issue")
    return item["repo"].casefold(), item["number"]


def valid_slot(value):
    return isinstance(value, str) and SLOT.fullmatch(value) is not None


def utc_body(value):
    """The textual timestamp is syntax only; server metadata orders claims."""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() != timedelta(0):
        raise ValueError("body-time-not-utc")


def read_claims(task, login, now):
    """Read FFC actor/branch claim syntax from complete actual REST comments.

    The approved pilot branch convention encodes the unique run; other
    claim formats, edited comments, or ambiguous ownership fail closed.
    """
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
        lines = c["body"].strip().splitlines()
        body = lines[0].strip() if lines else ""
        if not re.match(r"^(CLAIM|RELEASE|CONTINUE|STUCK|SWARM-CLAIM|SWARM-RELEASE)\b", body, re.I):
            continue
        claim, release, heartbeat = CLAIM.fullmatch(body), RELEASE.fullmatch(body), HEARTBEAT.fullmatch(body)
        if not (claim or release or heartbeat):
            raise ValueError("legacy-or-invalid-claim-needs-operator")
        if not isinstance(c.get("user"), dict) or c["user"].get("login", "").casefold() != login.casefold():
            raise ValueError("unexpected-swarm-principal")
        created, updated = timestamp(c.get("created_at")), timestamp(c.get("updated_at"))
        if created != updated or created > now:
            raise ValueError("edited-or-invalid-claim-time")
        if claim:
            slot, planned, stated = claim.groups()
            prefix = f"agent/{slot}/issue-{task['number']}-"
            if not planned.startswith(prefix) or not valid_slot(planned[len(prefix):]):
                raise ValueError("branch-outside-pilot-convention")
            utc_body(stated)
            events.append((created, cid, "claim", slot, planned[len(prefix):], None))
        elif release:
            slot, target, reason = release.groups()
            if reason != "lost the claim":
                utc_body(reason)
                # A normal release needs a complete handoff, not just a timestamp.
                if not all(any(line.startswith(label) and line[len(label):].strip()
                               for line in lines[1:]) for label in ("Tried:", "Failed:", "Next:")):
                    raise ValueError("release-handoff-incomplete")
            events.append((created, cid, "release", slot, None, int(target)))
        else:
            _, slot, target = heartbeat.groups()
            events.append((created, cid, "heartbeat", slot, None, int(target)))
    active = {}
    for at, cid, kind, slot, run, target in sorted(events):
        if kind == "claim":
            active[cid] = ((at, cid, slot, run), at)
        else:
            existing = active.get(target)
            if not existing or existing[0][2] != slot:
                raise ValueError("event-target-mismatch")
            if kind == "release":
                del active[target]
            elif at - existing[1] >= LEASE:
                raise ValueError("expired-claim-cannot-continue")
            else:
                active[target] = (existing[0], at)
    # FFC maintainer arbitration: lowest real comment ID among live claims.
    return sorted((event for event, last in active.values()
                   if now - last < LEASE or task.get("open_pr") is True), key=lambda e:e[1])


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
            folded_labels = {label.casefold() for label in labels}
            owners = {label[6:] for label in folded_labels if label.startswith("agent:")}
            if len(owners) > 1:
                return stop("ambiguous-owner-label")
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
                    and not folded_labels.intersection({"blocked", "admin-only", "claimed", "needs:clarke"})
                    and (not owners or owners <= {"any", slot})):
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
                            release=f"RELEASE: {slot} {event[1]} lost the claim")
            if not verify:
                return stop("slot-already-has-claim")
            if (k != (verify[0].casefold(), verify[1]) or event[1] != verify[2]):
                return stop("claim-verification-mismatch")
            task = next(t for t in tasks if key(t) == k)
            if (task["state"] != "open" or task["open_pr"] or task["assigned"]
                    or set(map(str.casefold, task["labels"])).intersection({"blocked", "admin-only", "needs:clarke"})):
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
                "claim": f"CLAIM: {slot} {branch(slot, run, k[1])} {now.isoformat()}", "branch": branch(slot, run, k[1])}
    except (ValueError, TypeError, KeyError, AttributeError):
        return stop("malformed-or-ambiguous-evidence")


def branch(slot, run, number):
    return f"agent/{slot}/issue-{number}-{run}"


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
