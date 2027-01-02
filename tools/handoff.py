"""Validate a minimal BYOA handoff envelope; read-only, never authorizes actions."""
import argparse
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from .plan_task import valid_repo, timestamp, fresh
except ImportError:
    from plan_task import valid_repo, timestamp, fresh

FIELDS = {"version", "mode", "repo", "issue", "login", "agent", "role", "stage",
          "observed_at", "claim_comment_id", "pr_number", "head_sha", "checks", "next"}
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")
SHA = re.compile(r"[0-9a-f]{40}")
STAGES = {"candidate", "claim-observed", "local-tested", "report-ready", "pr-open", "blocked"}
NEXT = {"verify-source", "request-mentor", "review-local-diff", "review-report",
        "independent-human-review", "stop"}
MAX_FILE = 8192


def positive_or_none(value):
    return value is None or (type(value) is int and value > 0)


def validate(packet, now):
    """Return a sanitized envelope or a generic rejection. No raw values on failure."""
    def reject(reason):
        return {"status": "stop", "reason": reason, "may_write": False}

    if not isinstance(packet, dict) or set(packet) != FIELDS:
        return reject("unexpected-or-missing-fields")
    if type(packet["version"]) is not int or packet["version"] != 1:
        return reject("unsupported-version")
    if packet["mode"] not in ("synthetic", "live-observed"):
        return reject("unknown-evidence-mode")
    repo, issue = packet["repo"], packet["issue"]
    if not valid_repo(repo) or type(issue) is not int or issue <= 0:
        return reject("invalid-issue-reference")
    login = packet["login"]
    if not isinstance(login, str) or not LOGIN.fullmatch(login):
        return reject("invalid-login")
    if packet["agent"] not in ("Claude", "Codex") or packet["role"] not in ("worker", "read-only-partner"):
        return reject("unknown-agent-or-role")
    stage, next_step = packet["stage"], packet["next"]
    if not isinstance(stage, str) or stage not in STAGES or not isinstance(next_step, str) or next_step not in NEXT:
        return reject("unknown-stage-or-next")
    claim, pr, head = packet["claim_comment_id"], packet["pr_number"], packet["head_sha"]
    if not positive_or_none(claim) or not positive_or_none(pr):
        return reject("invalid-claim-or-pr-reference")
    if head is not None and (not isinstance(head, str) or not SHA.fullmatch(head)):
        return reject("invalid-head-sha")
    if pr is not None and head is None:
        return reject("pr-head-missing")
    if packet["checks"] not in ("not-run", "pass", "fail", "unknown"):
        return reject("invalid-check-result")
    if packet["role"] == "read-only-partner" and (claim is not None or stage in ("claim-observed", "pr-open")):
        return reject("partner-cannot-claim-or-submit")
    if stage == "candidate" and (claim is not None or pr is not None or packet["checks"] != "not-run"):
        return reject("candidate-is-not-completed-work")
    if stage == "claim-observed" and (claim is None or pr is not None):
        return reject("claim-observation-incomplete")
    if stage == "local-tested" and (head is None or packet["checks"] not in ("pass", "fail")):
        return reject("test-evidence-incomplete")
    if stage == "report-ready" and pr is not None:
        return reject("report-is-not-pr")
    if stage == "pr-open" and (claim is None or pr is None or next_step != "independent-human-review"):
        return reject("pr-evidence-or-review-missing")
    try:
        observed = timestamp(packet["observed_at"])
        if observed > now:
            return reject("future-observation")
    except (ValueError, TypeError):
        return reject("invalid-observation-time")
    # Build links solely from validated components; never trust incoming URLs,
    # scope, command text or claimed permissions. A packet never proves access.
    root = f"https://github.com/{repo}"
    links = {} if packet["mode"] == "synthetic" else {
        "issue_url": f"{root}/issues/{issue}",
        "claim_url": f"{root}/issues/{issue}#issuecomment-{claim}" if claim else None,
        "pr_url": f"{root}/pull/{pr}" if pr else None,
    }
    return {"status": "handoff-only", "may_write": False, "requires_source_reread": True,
            "evidence_stale": not fresh(packet["observed_at"], now, timedelta(minutes=5)),
            "packet": {key: packet[key] for key in sorted(FIELDS)}, **links}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("--now", help="Synthetic test clock only")
    args = parser.parse_args()
    try:
        with args.packet.open("rb") as source:
            raw = source.read(MAX_FILE + 1)
        if len(raw) > MAX_FILE:
            raise ValueError("too large")
        def no_duplicates(pairs):
            data = {}
            for key, value in pairs:
                if key in data:
                    raise ValueError("duplicate key")
                data[key] = value
            return data
        packet = json.loads(raw, object_pairs_hook=no_duplicates)
        now = timestamp(args.now) if args.now else datetime.now(timezone.utc)
        result = validate(packet, now)
    except (OSError, ValueError, TypeError, RecursionError):
        result = {"status": "stop", "reason": "unreadable-or-ambiguous-packet", "may_write": False}
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "handoff-only" else 2


if __name__ == "__main__":
    raise SystemExit(main())
