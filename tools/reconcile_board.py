"""Intersect fresh public board-ready cards with the canonical GitHub search.

This is a read-only shortlist, not a task claim, eligibility or access decision.
Never store the public board as a second task database. Re-read original issues.
"""
import argparse
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from .plan_task import ISSUE_MAX_AGE, fresh, timestamp, valid_repo
    from .collect_evidence import MAX_TASKS, canonical_repo, ReadError
except ImportError:
    from plan_task import ISSUE_MAX_AGE, fresh, timestamp, valid_repo
    from collect_evidence import MAX_TASKS, canonical_repo, ReadError

# Public board has an hourly scheduled snapshot, with limited schedule jitter.
# This proposed local preflight age does not alter the site's refresh policy.
BOARD_MAX_AGE = timedelta(minutes=75)
MAX_CARDS = 10000
MAX_FILE_BYTES = 10 * 1024 * 1024


def reconcile(board, discovery, now):
    """Only consider the intersection. Unknown or duplicated evidence is excluded."""
    if (not isinstance(board, dict) or board.get("org") != "FreeForCharity"
            or not fresh(board.get("generated_at"), now, BOARD_MAX_AGE)):
        return stop("board-stale-or-invalid")
    if (not isinstance(discovery, dict) or discovery.get("availability_verified") is not False
            or not fresh(discovery.get("discovered_at"), now, ISSUE_MAX_AGE)):
        return stop("search-stale-or-invalid")
    refs, cards = discovery.get("candidate_refs"), board.get("cards")
    if (not isinstance(refs, list) or len(refs) > MAX_TASKS
            or not isinstance(cards, list) or len(cards) > MAX_CARDS):
        return stop("source-list-invalid-or-over-budget")
    wanted = {}
    for ref in refs:
        if not isinstance(ref, dict) or not valid_repo(ref.get("repo")) or type(ref.get("number")) is not int or ref["number"] <= 0:
            return stop("search-reference-invalid")
        try:
            repo = canonical_repo(ref["repo"])
        except ReadError:
            return stop("search-reference-invalid")
        key = (repo.casefold(), ref["number"])
        if key in wanted:
            return stop("duplicate-search-reference")
        wanted[key] = {"repo": repo, "number": ref["number"]}
    matches = {key: [] for key in wanted}
    for card in cards:
        if not isinstance(card, dict):
            return stop("malformed-board-card")
        bare = card.get("repo")
        number = card.get("number")
        if not isinstance(bare, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", bare) or type(number) is not int:
            # Public board cards may include non-issue records; do not interpret them.
            continue
        key = (f"FreeForCharity/{bare}".casefold(), number)
        if key in matches:
            matches[key].append(card)
    selected, omitted = [], []
    for key, ref in wanted.items():
        candidates = matches[key]
        reason = None
        if len(candidates) == 0:
            reason = "not-on-board"
        elif len(candidates) != 1:
            reason = "ambiguous-board-card"
        else:
            card = candidates[0]
            url = card.get("url")
            expected = f"https://github.com/{ref['repo']}/issues/{ref['number']}"
            if not isinstance(url, str) or url.casefold() != expected.casefold():
                reason = "board-reference-mismatch"
            elif card.get("stage") != "ready" or card.get("forVolunteers") is not True:
                reason = "board-not-volunteer-ready"
        if reason:
            omitted.append({**ref, "reason": reason})
        else:
            selected.append(ref)
    return {
        "status": "shortlist" if selected else "stop",
        "reason": "re-read-each-original-issue-before-claim" if selected else "no-board-search-overlap",
        "candidate_refs": selected,
        "omitted": omitted,
        "availability_verified": False,
        "board_generated_at": timestamp(board["generated_at"]).isoformat(),
        "search_discovered_at": timestamp(discovery["discovered_at"]).isoformat(),
    }


def stop(reason):
    return {"status": "stop", "reason": reason, "candidate_refs": [],
            "availability_verified": False}


def read_json(path):
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("file-too-large")
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("discovery", type=Path)
    parser.add_argument("--now", help="Fixture-only clock override")
    args = parser.parse_args()
    try:
        now = timestamp(args.now) if args.now else datetime.now(timezone.utc)
        result = reconcile(read_json(args.board), read_json(args.discovery), now)
    except (ValueError, TypeError, OSError):
        result = stop("unreadable-source-or-clock")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
