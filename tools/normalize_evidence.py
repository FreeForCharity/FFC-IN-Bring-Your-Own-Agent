"""Convert local GitHub issue/comment evidence to BYOA planner inputs.

No network calls, writes to GitHub, credential reads, or issue-body execution.
A trusted reader must supply complete, fresh evidence (see PLANNER-PILOT.md).
"""
import argparse
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from .plan_task import PRACTICE, ISSUE_MAX_AGE, fresh, timestamp, valid_repo
except ImportError:  # direct CLI
    from plan_task import PRACTICE, ISSUE_MAX_AGE, fresh, timestamp, valid_repo

LOGIN = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})"
CLAIM = re.compile(rf"CLAIM: @?({LOGIN}) with ([^,\r\n]{{1,80}}), (.+)", re.IGNORECASE)
RELEASE = re.compile(r"RELEASE(?::[^\r\n]*)?", re.IGNORECASE)
GLOBAL_FIELDS = (
    "version", "stop_requested", "limit_reached", "stop_at", "home_status",
    "home_checked_at", "review_checked_at", "review_waiting_since",
    "outside_open_pr_count", "outside_live_claim_count", "preferred_kinds",
    "allow_other_kinds",
)
SITE_FIELDS = (
    "checked_at", "apex_and_www_not_github", "cname_absent_or_staging",
    "preview_not_forwarding", "no_cutover_today", "not_public_primary",
)


def normalize_comments(comments, expected_count, complete, eligible_authors, practice, now):
    """Normalize exact protocol lines using actual metadata, never body dates.

    Unknown/malformed claim evidence raises ValueError instead of allowing work.
    A human can adjudicate ambiguous protocol comments in the source issue.
    """
    if (complete is not True or not isinstance(comments, list)
            or type(expected_count) is not int or expected_count < 0
            or len(comments) != expected_count):
        raise ValueError("comments-not-complete")
    if not isinstance(eligible_authors, dict):
        raise ValueError("eligibility-map-invalid")
    eligible = {}
    for login, allowed in eligible_authors.items():
        if not isinstance(login, str) or not re.fullmatch(LOGIN, login) or type(allowed) is not bool:
            raise ValueError("eligibility-map-invalid")
        key = login.casefold()
        if key in eligible and eligible[key] != allowed:
            raise ValueError("eligibility-map-ambiguous")
        eligible[key] = allowed
    result, seen = [], set()
    for comment in comments:
        if not isinstance(comment, dict):
            raise ValueError("comment-invalid")
        cid, body = comment.get("id"), comment.get("body")
        if type(cid) is not int or cid <= 0 or cid in seen or not isinstance(body, str):
            raise ValueError("comment-invalid-or-duplicate")
        seen.add(cid)
        # Only the first nonblank line is the protocol. Never interpret quoted
        # examples, fenced code, instructions or arbitrary comment prose.
        line = body.strip().splitlines()[0].strip() if body.strip() else ""
        claim_match = CLAIM.fullmatch(line)
        release_match = RELEASE.fullmatch(line)
        if not claim_match and not release_match:
            if re.match(r"^(?:CLAIM|RELEASE)\b", line, flags=re.IGNORECASE):
                raise ValueError("claim-protocol-ambiguous")
            continue
        user = comment.get("user")
        actual = user.get("login") if isinstance(user, dict) else None
        if not isinstance(actual, str) or not re.fullmatch(LOGIN, actual):
            raise ValueError("claim-author-invalid")
        try:
            created = timestamp(comment.get("created_at"))
            updated = timestamp(comment.get("updated_at"))
        except (ValueError, TypeError):
            raise ValueError("claim-timestamp-invalid") from None
        if updated < created or updated > now:
            raise ValueError("claim-timestamp-invalid")
        event = {"id": cid, "author": actual, "at": updated.isoformat()}
        if release_match:
            event["kind"] = "RELEASE"
        else:
            claimed, agent, stated = claim_match.groups()
            if claimed.casefold() != actual.casefold() or not agent.strip():
                raise ValueError("claim-author-mismatch")
            try:
                # The stated date is syntax only, not trusted in ordering.
                body_at = datetime.fromisoformat(stated.strip().replace(" UTC", "+00:00").replace("Z", "+00:00"))
                if body_at.utcoffset() != timedelta(0):
                    raise ValueError
            except (ValueError, TypeError):
                raise ValueError("claim-body-not-utc") from None
            event.update(kind="CLAIM", agent=agent.strip())
            if not practice:
                if actual.casefold() not in eligible:
                    raise ValueError("claim-author-eligibility-unknown")
                event["eligible_author"] = eligible[actual.casefold()]
        result.append(event)
    return result


def normalize_task(evidence, now):
    """Translate raw REST or connector records; missing facts fail closed."""
    if not isinstance(evidence, dict):
        raise ValueError("task-evidence-invalid")
    repo, issue = evidence.get("repository"), evidence.get("issue")
    if not isinstance(repo, dict) or not isinstance(issue, dict):
        raise ValueError("repository-or-issue-missing")
    name = repo.get("full_name", repo.get("repository_full_name"))
    number = issue.get("number", issue.get("issue_number"))
    if not valid_repo(name) or type(number) is not int or number <= 0:
        raise ValueError("issue-reference-invalid")
    if repo.get("visibility") != "public" or repo.get("archived") is not False or repo.get("disabled") is True:
        raise ValueError("repository-not-confirmed-public-active")
    # REST html_url or the connector's native browser URL (not API URL).
    url = issue.get("html_url", issue.get("url"))
    if not isinstance(url, str) or url.casefold() != f"https://github.com/{name}/issues/{number}".casefold():
        raise ValueError("issue-repository-mismatch")
    if issue.get("pull_request") is not None or issue.get("draft") is not None:
        raise ValueError("not-an-issue")
    observed = evidence.get("checked_at")
    if not fresh(observed, now, ISSUE_MAX_AGE):
        raise ValueError("issue-evidence-stale")
    labels, assignees = issue.get("labels"), issue.get("assignees")
    if not isinstance(labels, list) or not all(isinstance(label, dict) and isinstance(label.get("name"), str) for label in labels):
        raise ValueError("issue-labels-missing")
    # A connector exposing null is not proof of an empty array.
    if not isinstance(assignees, list):
        raise ValueError("assignee-evidence-missing")
    if (type(evidence.get("linked_open_pr")) is not bool
            or not fresh(evidence.get("linked_prs_checked_at"), now, ISSUE_MAX_AGE)):
        raise ValueError("linked-pr-evidence-missing-or-stale")
    if issue.get("state") not in ("open", "closed"):
        raise ValueError("issue-state-unknown")
    try:
        if timestamp(issue.get("created_at")) > now:
            raise ValueError
    except (ValueError, TypeError):
        raise ValueError("issue-time-invalid") from None
    if type(evidence.get("scope_verified")) is not bool:
        raise ValueError("scope-evidence-missing")
    practice = name.casefold() == PRACTICE
    events = normalize_comments(evidence.get("comments"), issue.get("comments"),
                                evidence.get("comments_complete"),
                                evidence.get("eligible_authors", {}), practice, now)
    result = {
        "repo": name, "number": number, "public": True, "state": issue.get("state"),
        "checked_at": observed, "created_at": issue.get("created_at"),
        "labels": [label["name"] for label in labels],
        "assigned": bool(assignees), "linked_open_pr": evidence["linked_open_pr"],
        "linked_prs_checked_at": evidence["linked_prs_checked_at"],
        "scope_verified": evidence["scope_verified"], "claim_scan_complete": True,
        "claim_events": events,
    }
    if not practice:
        site = evidence.get("site")
        if not isinstance(site, dict):
            raise ValueError("site-evidence-missing")
        result["site"] = {key: (site.get(key) if type(site.get(key)) is bool else None)
                          for key in SITE_FIELDS if key != "checked_at"}
        result["site"]["checked_at"] = (site.get("checked_at")
                                        if fresh(site.get("checked_at"), now, timedelta(hours=1)) else None)
    return result


def normalize_snapshot(bundle, now):
    if not isinstance(bundle, dict) or not isinstance(bundle.get("facts"), dict):
        raise ValueError("snapshot-facts-missing")
    records = bundle.get("issue_evidence")
    if not isinstance(records, list):
        raise ValueError("issue-evidence-list-missing")
    facts = bundle["facts"]
    output = {}
    for key in GLOBAL_FIELDS:
        value = facts.get(key)
        if key in ("version", "outside_open_pr_count", "outside_live_claim_count"):
            output[key] = value if type(value) is int else None
        elif key in ("stop_requested", "limit_reached", "allow_other_kinds"):
            output[key] = value if type(value) is bool else None
        elif key == "home_status":
            output[key] = value if value in ("none", "clear", "urgent", "pending") else None
        elif key == "preferred_kinds":
            allowed = ("kind:check", "kind:accessibility", "kind:content", "kind:docs", "kind:code")
            output[key] = value if isinstance(value, list) and all(item in allowed for item in value) else None
        elif key == "review_waiting_since":
            try:
                if not isinstance(value, list):
                    raise ValueError
                output[key] = [timestamp(item).isoformat() for item in value]
            except (ValueError, TypeError):
                output[key] = None
        else:
            try:
                output[key] = timestamp(value).isoformat()
            except (ValueError, TypeError):
                output[key] = None
    output["tasks"] = []
    skipped = []
    seen = set()
    for evidence in records:
        # Check duplicates before normalization, including a malformed duplicate.
        if isinstance(evidence, dict) and isinstance(evidence.get("repository"), dict) and isinstance(evidence.get("issue"), dict):
            repo = evidence["repository"]
            issue = evidence["issue"]
            name = repo.get("full_name", repo.get("repository_full_name"))
            number = issue.get("number", issue.get("issue_number"))
            if valid_repo(name) and type(number) is int:
                key = (name.casefold(), number)
                if key in seen:
                    raise ValueError("duplicate-issue-evidence")
                seen.add(key)
        try:
            output["tasks"].append(normalize_task(evidence, now))
        except ValueError as exc:
            # Error strings here are controlled codes, not raw issue bodies.
            skipped.append(str(exc))
    output["normalization_skipped"] = skipped
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--now", help="Test-only clock override")
    args = parser.parse_args()
    try:
        now = timestamp(args.now) if args.now else datetime.now(timezone.utc)
        bundle = json.loads(args.evidence.read_text(encoding="utf-8"))
        result = normalize_snapshot(bundle, now)
    except (ValueError, TypeError, OSError):
        # Never echo raw inputs, errors or credentials.
        result = {"version": 0, "normalization_skipped": ["unreadable-or-ambiguous-evidence"]}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
