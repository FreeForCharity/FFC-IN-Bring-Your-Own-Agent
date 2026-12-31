"""Read-only public GitHub evidence collection through a volunteer's existing gh login.

Discovery returns references, not permissions or availability. Collection requires separately
verified mentor/worker facts, never writes or claims an issue, and does not change authentication.
"""
import argparse
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

try:
    from .normalize_evidence import normalize_snapshot
    from .plan_task import ISSUE_MAX_AGE, PRACTICE, fresh, valid_repo
except ImportError:
    from normalize_evidence import normalize_snapshot
    from plan_task import ISSUE_MAX_AGE, PRACTICE, fresh, valid_repo

MAX_TASKS = 10
MAX_OUTPUT_BYTES = 4 * 1024 * 1024
MAX_COMMENT_PAGES = 10
SEARCH = "org:FreeForCharity is:public is:issue is:open label:agent-welcome -label:claimed"
REPO_ENDPOINT = re.compile(r"/repos/FreeForCharity/([A-Za-z0-9_.-]+)(?:/issues/[1-9][0-9]*(?:/comments\?per_page=100)?)?")


class ReadError(ValueError):
    """Only controlled error codes are exposed to the user."""


def decode_pages(raw):
    """gh 2.46 concatenates JSON arrays with --paginate; support that format."""
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > MAX_OUTPUT_BYTES:
        raise ReadError("response-too-large")
    decoder = json.JSONDecoder()
    pos = 0
    pages = []
    while pos < len(raw):
        while pos < len(raw) and raw[pos].isspace():
            pos += 1
        if pos == len(raw):
            break
        try:
            value, pos = decoder.raw_decode(raw, pos)
        except ValueError:
            raise ReadError("invalid-json-response") from None
        if not isinstance(value, list):
            raise ReadError("invalid-pagination-response")
        pages.append(value)
        if len(pages) > MAX_COMMENT_PAGES:
            raise ReadError("too-many-comment-pages")
    if not pages:
        raise ReadError("missing-pagination-response")
    return [item for page in pages for item in page]


def gh_read(endpoint, paginate=False):
    """Only use this with endpoints built from validated org/repo and numeric IDs."""
    # No arbitrary hosts, methods, shell expansion, token retrieval, or login.
    match = REPO_ENDPOINT.fullmatch(endpoint) if isinstance(endpoint, str) else None
    allowed = bool(match and match.group(1) not in (".", ".."))
    if isinstance(endpoint, str) and endpoint.startswith("/search/issues?"):
        q = parse_qs(endpoint.split("?", 1)[1], keep_blank_values=True)
        allowed = (set(q) == {"q", "sort", "order", "per_page"} and q["q"] == [SEARCH]
                   and q["sort"] == ["created"] and q["order"] == ["asc"]
                   and q["per_page"] in [[str(n)] for n in range(1, MAX_TASKS+1)])
    if not allowed or (paginate and not endpoint.endswith("/comments?per_page=100")):
        raise ReadError("endpoint-outside-pilot")
    args = ["gh", "api", "--hostname", "github.com", "--method", "GET"]
    if paginate:
        args.append("--paginate")
    args.append(endpoint)
    env = dict(os.environ, GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1",
               GH_NO_EXTENSION_UPDATE_NOTIFIER="1", GH_DEBUG="")
    try:
        result = subprocess.run(args, capture_output=True, text=True, check=False,
                                shell=False, timeout=30, env=env)
    except (OSError, subprocess.TimeoutExpired):
        raise ReadError("github-read-unavailable") from None
    if result.returncode:
        # Stderr may contain authentication or private diagnostic information.
        raise ReadError("github-read-failed")
    if len(result.stdout.encode("utf-8")) > MAX_OUTPUT_BYTES:
        raise ReadError("response-too-large")
    if paginate:
        return decode_pages(result.stdout)
    try:
        value = json.loads(result.stdout)
    except ValueError:
        raise ReadError("invalid-json-response") from None
    if not isinstance(value, dict):
        raise ReadError("invalid-object-response")
    return value


def canonical_repo(repo):
    if not valid_repo(repo) or repo.split("/", 1)[1] in (".", ".."):
        raise ReadError("invalid-repository")
    return "FreeForCharity/" + repo.split("/", 1)[1]


def discover(read=gh_read, limit=MAX_TASKS, clock=lambda: datetime.now(timezone.utc)):
    """Canonical GitHub search; references only, never assume eligibility."""
    if type(limit) is not int or not 1 <= limit <= MAX_TASKS:
        raise ReadError("invalid-discovery-limit")
    query = urlencode({
        "q": SEARCH,
        "sort": "created", "order": "asc", "per_page": limit,
    })
    response = read("/search/issues?" + query)
    if response.get("incomplete_results") is not False or not isinstance(response.get("items"), list):
        raise ReadError("search-incomplete")
    refs = []
    seen = set()
    for item in response["items"]:
        if not isinstance(item, dict) or item.get("pull_request") is not None:
            raise ReadError("search-item-invalid")
        url = item.get("html_url")
        number = item.get("number")
        if not isinstance(url, str) or type(number) is not int or number <= 0:
            raise ReadError("search-item-invalid")
        parsed = urlsplit(url)
        pieces = parsed.path.strip("/").split("/")
        if (parsed.scheme != "https" or parsed.netloc != "github.com" or len(pieces) != 4
                or pieces[2] != "issues" or pieces[3] != str(number)):
            raise ReadError("search-reference-invalid")
        repo = canonical_repo("/".join(pieces[:2]))
        key = (repo.casefold(), number)
        if key in seen:
            raise ReadError("duplicate-search-reference")
        seen.add(key)
        refs.append({"repo": repo, "number": number})
    if len(refs) > limit:
        raise ReadError("search-limit-exceeded")
    return {"candidate_refs": refs, "availability_verified": False, "discovered_at": clock().isoformat()}


def issue_signature(record):
    """Compare relevant snapshots before/after comment collection."""
    if not isinstance(record, dict):
        raise ReadError("issue-not-object")
    keys = ("id", "number", "state", "updated_at", "comments", "assignees", "labels")
    if any(key not in record for key in keys):
        raise ReadError("issue-state-incomplete")
    return tuple(record[key] for key in keys)


def collect_task(entry, read, clock):
    """GET only repository metadata, issue and bounded comment pages; then reread."""
    if not isinstance(entry, dict):
        raise ReadError("manifest-entry-invalid")
    name = canonical_repo(entry.get("repo"))
    number = entry.get("number")
    if type(number) is not int or number <= 0:
        raise ReadError("invalid-issue-number")
    base = "/repos/" + name
    repo = read(base)
    # Stop before reading issues in any repository not explicitly public.
    if (repo.get("visibility") != "public" or repo.get("archived") is not False
            or repo.get("disabled") is True
            or not isinstance(repo.get("full_name"), str)
            or repo["full_name"].casefold() != name.casefold()):
        raise ReadError("repository-not-confirmed-public-active")
    endpoint = f"{base}/issues/{number}"
    before = read(endpoint)
    signature = issue_signature(before)
    if (before.get("number") != number or before.get("pull_request") is not None
            or not isinstance(before.get("html_url"), str)
            or before["html_url"].casefold() != f"https://github.com/{name}/issues/{number}".casefold()):
        raise ReadError("issue-reference-mismatch")
    if type(before["comments"]) is not int or not 0 <= before["comments"] <= MAX_COMMENT_PAGES * 100:
        raise ReadError("comment-count-outside-budget")
    if before["state"] != "open":
        raise ReadError("issue-not-open")
    # Use paginated endpoint even for an issue claiming zero comments: detect a new claim.
    comments = read(endpoint + "/comments?per_page=100", paginate=True)
    after = read(endpoint)
    if issue_signature(after) != signature or not isinstance(comments, list) or len(comments) != after["comments"]:
        raise ReadError("issue-changed-during-read")
    now = clock()
    # Independently supplied facts must be fresh, and are never manufactured by this reader.
    eligible = entry.get("eligible_authors", {})
    if name.casefold() != PRACTICE and not fresh(entry.get("eligible_checked_at"), now, ISSUE_MAX_AGE):
        eligible = {}
    result = {
        "repository": repo, "issue": after, "comments": comments, "comments_complete": True,
        "checked_at": now.isoformat(), "linked_open_pr": entry.get("linked_open_pr"),
        "linked_prs_checked_at": entry.get("linked_prs_checked_at"),
        "scope_verified": entry.get("scope_verified") if fresh(entry.get("scope_checked_at"), now, ISSUE_MAX_AGE) else None,
        "eligible_authors": eligible, "site": entry.get("site"),
    }
    return result


def collect_manifest(manifest, read=gh_read, clock=lambda: datetime.now(timezone.utc)):
    """Return normalized planner facts, not raw comments or arbitrary API response data."""
    if not isinstance(manifest, dict) or not isinstance(manifest.get("facts"), dict):
        raise ReadError("manifest-facts-missing")
    entries = manifest.get("tasks")
    if not isinstance(entries, list) or len(entries) > MAX_TASKS:
        raise ReadError("manifest-task-count-invalid")
    # Validate all references first, so duplicate/bad entries cannot cause duplicate API calls.
    refs = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ReadError("manifest-entry-invalid")
        name, number = canonical_repo(entry.get("repo")), entry.get("number")
        if type(number) is not int or number <= 0 or (name.casefold(), number) in refs:
            raise ReadError("invalid-or-duplicate-manifest-reference")
        refs.add((name.casefold(), number))
    evidence, skipped = [], []
    for entry in entries:
        try:
            evidence.append(collect_task(entry, read, clock))
        except ReadError as exc:
            skipped.append({"repo": canonical_repo(entry["repo"]), "number": entry["number"], "reason": str(exc)})
            if str(exc) in ("github-read-failed", "github-read-unavailable"):
                break  # no retry storm or alternate auth; stop on transport/auth failure
    now = clock()
    snapshot = normalize_snapshot({"facts": manifest["facts"], "issue_evidence": evidence}, now)
    snapshot["collection_skipped"] = skipped
    # Whole scan is not usable after transport failure; no partial queue planner result.
    if any(item["reason"] in ("github-read-failed", "github-read-unavailable") for item in skipped):
        snapshot["version"] = 0
        snapshot["tasks"] = []
    return snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    discover_cmd = sub.add_parser("discover")
    discover_cmd.add_argument("--limit", type=int, default=MAX_TASKS)
    collect_cmd = sub.add_parser("collect")
    collect_cmd.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "discover":
            result = discover(limit=args.limit)
        else:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            result = collect_manifest(manifest)
    except (ReadError, ValueError, TypeError, OSError):
        result = {"version": 0, "error": "read-or-manifest-unavailable", "availability_verified": False}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
