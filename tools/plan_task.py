"""Read-only BYOA task planner. Input is verified, normalized GitHub evidence.
No network calls, issue writes, claims, token use, or merges occur here.
"""
import argparse
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

PRACTICE = "freeforcharity/ffc-ex-makeacalendarinvite.org"
REPO = re.compile(r"FreeForCharity/[A-Za-z0-9_.-]+", re.IGNORECASE)
ISSUE_MAX_AGE = timedelta(minutes=5)
SITE_MAX_AGE = timedelta(hours=1)
CLAIM_AGE = timedelta(hours=48)
REVIEW_AGE = timedelta(days=3)


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("missing UTC timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must specify a timezone")
    return parsed.astimezone(timezone.utc)


def fresh(value, now, limit):
    try:
        age = now - timestamp(value)
        return timedelta(0) <= age <= limit
    except (TypeError, ValueError):
        return False


def outcome(status, reason, **extra):
    return {"status": status, "reason": reason, **extra}


def valid_repo(repo):
    return (isinstance(repo, str) and bool(REPO.fullmatch(repo))
            and repo.rsplit("/", 1)[1] not in (".", ".."))


def active_claim(events, now, practice):
    """Return winner or None. Invalid/ambiguous evidence raises ValueError.

    Events are normalized by a trusted reader from actual comment author,
    effective timestamp (edit time if edited) and ID, never comment assertions.
    Only protocol-shaped CLAIM and RELEASE events are supplied.
    """
    if not isinstance(events, list):
        raise ValueError("missing claim history")
    parsed = []
    ids = set()
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("invalid event")
        at = timestamp(event.get("at"))
        identifier = event.get("id")
        author = event.get("author")
        kind = event.get("kind")
        agent = event.get("agent")
        if (type(identifier) is not int or identifier <= 0 or identifier in ids
                or not isinstance(author, str) or not author.strip()
                or kind not in ("CLAIM", "RELEASE") or at > now
                or (kind == "CLAIM" and (not isinstance(agent, str) or not agent.strip()))
                or (kind == "CLAIM" and not practice
                    and type(event.get("eligible_author")) is not bool)):
            raise ValueError("malformed or incomplete claim evidence")
        ids.add(identifier)
        parsed.append((at, identifier, event))
    winner = None
    for at, _, event in sorted(parsed, key=lambda item: item[:2]):
        if winner and at - winner[0] >= CLAIM_AGE:
            winner = None
        if event["kind"] == "RELEASE":
            if winner and event["author"].casefold() == winner[1]["author"].casefold():
                winner = None
        elif practice or event.get("eligible_author") is True:
            if winner is None:
                winner = (at, event)
            elif event["author"].casefold() == winner[1]["author"].casefold():
                # Two agents on one login cannot safely release by login alone.
                raise ValueError("same-account concurrent claims; mentor adjudication needed")
    if winner and now - winner[0] < CLAIM_AGE:
        return winner[1]
    return None


def task_reason(task, now):
    if not isinstance(task, dict):
        return "invalid-task"
    repo, number = task.get("repo"), task.get("number")
    if not valid_repo(repo) or type(number) is not int or number <= 0:
        return "invalid-reference"
    if task.get("public") is not True or not fresh(task.get("checked_at"), now, ISSUE_MAX_AGE):
        return "issue-evidence-missing-or-stale"
    if task.get("state") != "open":
        return "not-open"
    labels = task.get("labels")
    if not isinstance(labels, list) or any(not isinstance(label, str) for label in labels):
        return "labels-unknown"
    labels = {label.casefold() for label in labels}
    if "agent-welcome" not in labels or labels.intersection({"claimed", "blocked", "admin-only"}):
        return "not-available-by-label"
    if (task.get("assigned") is not False or task.get("linked_open_pr") is not False
            or not fresh(task.get("linked_prs_checked_at"), now, ISSUE_MAX_AGE)):
        return "assigned-or-pr-unknown-or-open"
    if task.get("scope_verified") is not True:
        return "scope-or-reviewer-not-verified"
    practice = repo.casefold() == PRACTICE
    if not practice:
        site = task.get("site")
        if not isinstance(site, dict) or not fresh(site.get("checked_at"), now, SITE_MAX_AGE):
            return "site-evidence-missing-or-stale"
        required = ("apex_and_www_not_github", "cname_absent_or_staging",
                    "preview_not_forwarding", "no_cutover_today", "not_public_primary")
        if any(site.get(key) is not True for key in required):
            return "live-or-uncertain-site"
    if task.get("claim_scan_complete") is not True:
        return "claim-history-incomplete"
    try:
        if active_claim(task.get("claim_events"), now, practice):
            return "active-claim"
        if timestamp(task.get("created_at")) > now:
            return "creation-time-invalid"
    except (ValueError, TypeError):
        return "claim-or-time-evidence-invalid"
    return None


def plan(snapshot, now):
    """Pick one candidate; never assume a claim has been acquired."""
    if (not isinstance(snapshot, dict) or type(snapshot.get("version")) is not int
            or snapshot.get("version") != 1):
        return outcome("stop", "unsupported-snapshot")
    if snapshot.get("stop_requested") is not False or snapshot.get("limit_reached") is not False:
        return outcome("stop", "stop-or-allowance-unknown-or-reached")
    try:
        if timestamp(snapshot.get("stop_at")) <= now:
            return outcome("stop", "time-window-ended")
    except (ValueError, TypeError):
        return outcome("stop", "time-window-unknown")
    if (snapshot.get("home_status") not in ("clear", "none")
            or not fresh(snapshot.get("home_checked_at"), now, ISSUE_MAX_AGE)):
        return outcome("stop", "home-charity-first-or-unknown")
    if not fresh(snapshot.get("review_checked_at"), now, ISSUE_MAX_AGE):
        return outcome("stop", "review-queue-evidence-stale")
    waiting = snapshot.get("review_waiting_since")
    if not isinstance(waiting, list):
        return outcome("stop", "review-queue-unknown")
    try:
        ages = [now - timestamp(value) for value in waiting]
        if any(age < timedelta(0) for age in ages):
            return outcome("stop", "review-queue-invalid")
        if len(ages) > 5 or any(age > REVIEW_AGE for age in ages):
            return outcome("stop", "review-queue-paused")
    except (ValueError, TypeError):
        return outcome("stop", "review-queue-invalid")
    if type(snapshot.get("outside_open_pr_count")) is not int or snapshot["outside_open_pr_count"] != 0:
        return outcome("stop", "existing-outside-pr-or-unknown")
    if type(snapshot.get("outside_live_claim_count")) is not int or snapshot["outside_live_claim_count"] != 0:
        return outcome("stop", "existing-outside-claim-or-unknown")
    preferences = snapshot.get("preferred_kinds")
    allow_other = snapshot.get("allow_other_kinds")
    if (not isinstance(preferences, list) or any(kind not in ("kind:check", "kind:accessibility",
            "kind:content", "kind:docs", "kind:code") for kind in preferences)
            or type(allow_other) is not bool):
        return outcome("stop", "preferences-unknown")
    tasks = snapshot.get("tasks")
    if not isinstance(tasks, list):
        return outcome("stop", "task-list-unknown")
    seen = set()
    available = []
    skipped = []
    for task in tasks:
        if isinstance(task, dict) and valid_repo(task.get("repo")) and type(task.get("number")) is int:
            key = (task["repo"].casefold(), task["number"])
            if key in seen:
                return outcome("stop", "duplicate-task-evidence")
            seen.add(key)
        reason = task_reason(task, now)
        if reason:
            skipped.append(reason)
        else:
            ranks = [i for i, kind in enumerate(preferences) if kind in {label.casefold() for label in task["labels"]}]
            if preferences and not ranks and not allow_other:
                skipped.append("outside-kind-preference")
            else:
                available.append((min(ranks, default=len(preferences)), task))
    if not available:
        return outcome("stop", "no-eligible-task", skipped=skipped)
    _, chosen = min(available, key=lambda entry: (entry[0], timestamp(entry[1]["created_at"]),
                                                       entry[1]["repo"].casefold(), entry[1]["number"]))
    return outcome("candidate", "re-read-claim-wait-one-minute-re-read", repo=chosen["repo"],
                   number=chosen["number"], skipped=skipped)


def verify_claim(snapshot, now, repo, number, worker, agent, comment_id):
    """Verify the post-claim re-read, not access or permission to write.

    A trusted reader must refresh *all* facts after the one-minute wait.
    No GitHub mutation is performed, including release on failure.
    """
    if (not isinstance(snapshot, dict) or not valid_repo(repo) or type(number) is not int
            or number <= 0 or not isinstance(worker, str) or not worker.strip()
            or not isinstance(agent, str) or not agent.strip()
            or type(comment_id) is not int or comment_id <= 0):
        return outcome("stop", "claim-verification-input-invalid")
    if type(snapshot.get("outside_live_claim_count")) is not int or snapshot["outside_live_claim_count"] != 1:
        return outcome("stop", "must-have-exactly-one-outside-claim")
    tasks = snapshot.get("tasks")
    if not isinstance(tasks, list):
        return outcome("stop", "task-list-unknown")
    matches = [task for task in tasks if isinstance(task, dict) and valid_repo(task.get("repo"))
               and task["repo"].casefold() == repo.casefold() and task.get("number") == number]
    if len(matches) != 1:
        return outcome("stop", "claim-task-absent-or-ambiguous")
    task = matches[0]
    if task.get("claim_scan_complete") is not True:
        return outcome("stop", "claim-history-incomplete")
    try:
        winner = active_claim(task.get("claim_events"), now, repo.casefold() == PRACTICE)
        if (not winner or winner["id"] != comment_id
                or winner["author"].casefold() != worker.casefold() or winner["agent"] != agent):
            return outcome("stop", "own-claim-not-winning")
        ready_at = timestamp(winner["at"]) + timedelta(minutes=1)
        if now < ready_at:
            return outcome("stop", "one-minute-reread-required")
        reads = [task.get("checked_at"), task.get("linked_prs_checked_at"),
                 snapshot.get("home_checked_at"), snapshot.get("review_checked_at")]
        if repo.casefold() != PRACTICE:
            site = task.get("site")
            reads.append(site.get("checked_at") if isinstance(site, dict) else None)
        if any(timestamp(read) < ready_at for read in reads):
            return outcome("stop", "one-minute-reread-required")
    except (TypeError, ValueError):
        return outcome("stop", "claim-evidence-invalid-or-ambiguous")
    # Reuse normal eligibility / stop gates. The only differences are the one
    # verified claim and its expected claimed label. No other label is ignored.
    sanitized = dict(task, claim_events=[])
    if isinstance(task.get("labels"), list):
        sanitized["labels"] = [label for label in task["labels"]
                               if not isinstance(label, str) or label.casefold() != "claimed"]
    current = dict(snapshot, outside_live_claim_count=0, tasks=[sanitized])
    gate = plan(current, now)
    if gate["status"] != "candidate":
        return outcome("stop", "post-claim-gate-failed", gate=gate)
    return outcome("claim-verified", "winner-confirmed-not-write-access", repo=repo,
                   number=number, comment_id=comment_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--now", help="Test-only clock override; ISO-8601 offset required")
    parser.add_argument("--verify-claim", nargs=5, metavar=("REPO", "ISSUE", "LOGIN", "AGENT", "COMMENT_ID"),
                        help="Verify one claim after the required fresh re-read")
    args = parser.parse_args()
    try:
        now = timestamp(args.now) if args.now else datetime.now(timezone.utc)
        data = json.loads(args.snapshot.read_text(encoding="utf-8"))
        if args.verify_claim:
            repo, issue, worker, agent, comment = args.verify_claim
            result = verify_claim(data, now, repo, int(issue), worker, agent, int(comment))
        else:
            result = plan(data, now)
    except (OSError, ValueError, TypeError):
        result = outcome("stop", "unreadable-snapshot-or-clock")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
