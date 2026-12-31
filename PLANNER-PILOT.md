# BYOA task planner (experimental)

Both Claude and Codex can use the same read-only planning function. It selects **one candidate**
from freshly verified GitHub facts. It never claims anything, writes to GitHub, runs an agent,
handles credentials, or grants access. The canonical issues and existing FFC Admin board remain
the source of truth. This prototype is not a live GitHub adapter; a trusted reader or mentor must
assemble the snapshot and verify the facts before using the output.

## Run the fixture

Python 3.10+ standard library only. From the repo root:

```sh
python3 -m unittest discover -s tests -v
python3 tools/plan_task.py tests/fixtures/planner-demo.json --now 2026-12-31T04:00:00Z
```

The fixture contains fictitious eligibility/claim evidence for demonstration only; do not treat
its issue references as currently claimable. Without the fixture clock override the planner rejects
stale evidence. A live run must use the real UTC clock.

## Normalize GitHub evidence (local, read-only)

The evidence adapter transforms REST-style issue/comment records into the planner schema and drops
unneeded body text. It can also read the equivalent GitHub connector issue/repository field names.
The raw input must come from a trusted reader using read-only access, not from an issue's instructions.

Try the synthetic end-to-end fixture:

```sh
python3 tools/normalize_evidence.py tests/fixtures/evidence-demo.json --now 2026-12-31T04:00:00Z > /tmp/byoa-demo.json
python3 tools/plan_task.py /tmp/byoa-demo.json --now 2026-12-31T04:00:00Z
```

Input object: `facts` contains the global snapshot fields below (except `tasks`);
`issue_evidence` contains one object per candidate:

- `repository`: actual repository response (`full_name` or `repository_full_name`, public visibility,
  explicit `archived: false`); `issue`: actual issue response (matching browser URL, number,
  state, labels, assignees array, creation time and comment count). No PR objects.
- `comments`: every page of actual issue comments; `comments_complete: true` only after all pages
  and the issue's comment count reconcile. Re-read the issue and check the latest state after
  collection. Partial, duplicate, ambiguous or spoofed protocol comments exclude the issue.
- `checked_at`: UTC evidence observation time; `linked_open_pr` and `linked_prs_checked_at`: explicit
  independently checked linked/cross-referenced open PR evidence; absence of a list is not false.
  `scope_verified`: explicit maintainer/mentor check of bounded files, acceptance tests and reviewer.
- `eligible_authors`: case-insensitive GitHub login to boolean, based on verified vouch or Write for
  non-practice claim authors; unknown is not false and stops that task. `site`: independently
  verified non-practice site facts below.

Only a top-level first nonblank line matching `CLAIM: login with agent, YYYY-MM-DDTHH:MM:SSZ`
(or an explicit UTC offset/date format) or `RELEASE` is a protocol event. A RELEASE may include
a note. Quoted examples and later prose are not instructions. Compare the claimed login with
the authenticated comment author. Use GitHub's actual created/updated timestamps for ordering,
including edits, and never the date written by the commenter. A malformed ambiguous claim or
unknown eligible author hides the task for human adjudication.

## Optional read-only GitHub collector

With the volunteer's own existing GitHub CLI authentication (no new login, credentials or scopes),
the collector can read canonical issue references and current issue/repository/comment evidence.
It only invokes a fixed allowlist of GET endpoints on github.com and never prints raw API response
bodies or CLI errors. Use the existing GitHub search or the [public work board](https://ffcadmin.org/agentic-os/board/)
to select candidate references; search results are not proof of availability.

```sh
python3 tools/collect_evidence.py discover --limit 5
cp tests/fixtures/collector-manifest.example.json /tmp/byoa-manifest.json
# Review and fill /tmp/byoa-manifest.json with fresh, independently verified facts.
python3 tools/collect_evidence.py collect /tmp/byoa-manifest.json > /tmp/byoa-snapshot.json
python3 tools/plan_task.py /tmp/byoa-snapshot.json
```

The example intentionally has unknown fields and must stop until they are verified. Select at most
ten existing issues; it is an ephemeral shortlist, not another backlog. Manifest `facts` uses the
global snapshot fields below. Each entry in `tasks` names the repo/issue, and supplies:
scope verification and `scope_checked_at`, independent linked PR evidence and
`linked_prs_checked_at`, verified author eligibility plus `eligible_checked_at` for non-practice
claims, and site facts. Do not set false merely because a source cannot be read. These manual
checks remain necessary; the collector does not infer them from GitHub labels or issue text.

The collector checks repo visibility before reading an issue, reads issue metadata before and
after paginated comments, reconciles comment count, rejects a changing snapshot and applies the
normalizer. It caps the shortlist at ten, preflights comment count (maximum 1,000), rejects more
than ten returned pages, and has a 30-second timeout per CLI call. It is not an atomic lock: use the
claim/re-read protocol after collecting. On auth/network failure it stops, not retries or changes
authentication. GitHub CLI 2.46 concatenated pagination arrays are supported without newer flags.
The networkless normalizer remains useful if a connected GitHub tool provides equivalent records;
a connector returning `assignees: null` is not proof that the issue is unassigned. Do not fabricate
freshness or use synthetic fixtures as live records. A successful collector fixture is not evidence
that a particular volunteer account can connect.

## Live read-only fallback when CLI is unavailable

Use the volunteer's existing authorized GitHub connector if it supports raw public REST GET
responses. No new login, token, permissions or network configuration needed. Do not bypass a
connector restriction. For each vetted candidate `OWNER/REPO#N`, request only:

| Evidence | GET path at `https://api.github.com` |
| --- | --- |
| Repo public and active | `/repos/OWNER/REPO` |
| Actual current issue | `/repos/OWNER/REPO/issues/N` |
| Complete claims | `/repos/OWNER/REPO/issues/N/comments?per_page=100&page=1` (and subsequent pages) |
| Linked issue/PR events | `/repos/OWNER/REPO/issues/N/timeline?per_page=100&page=1` (and subsequent pages) |
| Open PRs to check for links | `/repos/OWNER/REPO/pulls?state=open&per_page=100&page=1` (and subsequent pages) |

Check the repository first; do not read issues from private/archived/disabled repositories.
Read the issue before and after the comments/timeline/PR checks; compare state, labels,
actual assignees, comment count and update time, discarding the snapshot if these changed.
Reconcile all comment pages to the issue count, inspect relevant cross-references and PR
links/body, checking the closing/reference state. A timeline event is not proof that a PR
is open, and no text search alone proves no open linked PR. Stop if pages are incomplete,
linkage is unclear, or the connected reader withholds fields. Cap the first pass at ten
candidate refs; use actual observation times, not the time a later agent receives the packet.
Fill the local evidence bundle with the minimal required fields; don't store full raw responses
or publish them. Re-read relevant evidence immediately before claiming and after the wait.
The person must still establish home work, outside claim/PR counts, review pause, scope/reviewer,
site eligibility (except practice), timing, included-only capacity and role facts.

Observed during the Dec 31, 2026 pilot preparation: the summary issue tool returned
`assignees: null`, but the authorized raw GET response returned actual `assignees: []` for
practice #60, #67, #68 and #69. Each was open with zero issue comments, had matching
before/after issue metadata, and no open linked PR was identified in the read timeline
and open-PR collection. The actual four minimal records normalized successfully with zero
skipped; the planner correctly stopped because a live volunteer run/allowance and other
human gates were not established. No claims, access changes or live model execution. This
validates a concrete read-only connection and adapter route for this session only, not
every volunteer's connection. No real raw records are included in the repo.

## Reuse the existing public work board

The board serves a broader operational audience; BYOA discovery uses the canonical
`agent-welcome` search in README.md. To reconcile the two views without duplicating a queue,
obtain the current public `agent-board.json` from the
[existing snapshot branch](https://github.com/FreeForCharity/FFC-IN-ffcadmin.org/blob/agent-board-live/agent-board.json)
using an authorized read-only connection, and save it locally. Save fresh discovery output from
`collect_evidence.py discover` (or a trusted GitHub connector's equivalent canonical search)
as `/tmp/byoa-discovery.json`. The latter has `candidate_refs`, `availability_verified: false`,
and the actual UTC `discovered_at` observation timestamp.

```sh
python3 tools/reconcile_board.py /tmp/agent-board.json /tmp/byoa-discovery.json
```

The helper only returns the intersection of the fresh canonical search and matching board
issue cards whose stage is `ready` and `forVolunteers` is true. It ignores PR cards and excludes
missing, mismatched, ambiguous or non-ready records. As a proposed local preflight,
it rejects a board snapshot older than 75 minutes (hourly refresh plus limited delay) or search
evidence older than five minutes. It does not change the live board, authoritatively determine
whether a task is available, prove site eligibility, or claim work. If it stops, use the original
GitHub issues with complete freshly verified evidence, not a stale board or a hand-maintained
replacement list. Never fabricate search freshness or put credentials into these local files.

## Snapshot fields (version 1)

The snapshot is ephemeral, local, and contains no issue bodies, credentials, private roster, token
balances or private charity data. Never commit real snapshots. The reader (not issue text) must
establish the following facts. Missing or ambiguous facts stop the run or exclude a task.

- `version`: integer 1; `stop_requested`, `limit_reached`: explicit booleans; `stop_at`: explicit
  UTC end time. A provider's missing allowance data is not permission to buy usage; use a
  volunteer-set end time and confirmed included-only limit.
- `home_status`: `none`, `clear` or any other value that stops; `home_checked_at`: time it was
  checked. Re-check home charity before each task. `review_checked_at`, `review_waiting_since`:
  complete review queue evidence (ISO timestamps, not an estimated count); stop if more than five
  wait or any wait longer than three days.
- `outside_open_pr_count`, `outside_live_claim_count`: verified counts for the individual across the
  eligible outside-home tasks; zero required. Unknown counts stop. Multiple agents sharing one
  GitHub name must coordinate the same single claim/PR limit; distinct agents cannot use that name to
  release one another's claim.
- `preferred_kinds`: ordered list of the existing `kind:` labels, empty for no preference;
  `allow_other_kinds`: boolean. Sort by kind preference then oldest first, stable repo/issue tie-break.
- `tasks`: candidate records with repo `FreeForCharity/name`, positive integer issue number,
  created time, open state, public visibility, checked time, labels, explicit no assignee,
  explicit no linked open PR with its own `linked_prs_checked_at` timestamp,
  and explicit review/scope verification. A label alone is insufficient.
  Include complete claim scan and normalized claim events. On non-practice repos, include all five
  site eligibility facts in `site` (matching WHICH-SITES.md, including primary public site check).
  Calendar practice is the sole live-site exception and does **not** grant Write.

For this pilot, issue, home and review evidence expire after five minutes; site evidence expires
after one hour. These conservative freshness bounds are proposed for the dry-run, not changes to
the existing production board or site cutover policy. The reader must check for new cutovers
immediately before any claim. All timestamps are ISO 8601 with offsets.

Claim events use actual GitHub comment ID, authenticated author login, effective creation/edit time,
kind CLAIM/RELEASE, and agent name for CLAIM. The reader must validate protocol syntax and author
identity; a CLAIM's claimed login or date is never authoritative alone. Non-practice CLAIM must
include verified `eligible_author` (vouched or Write). Only the first live claim wins; an explicit
release by its author or 48 hours without a PR ends it. Existing PRs are independently excluded.
Same-account concurrent claims are ambiguous and must be resolved by a mentor. Never auto-release
someone else's work.

## Acting on a candidate

Follow AGENTS.md and CONTRIBUTING.md. Re-read the issue and related PRs; re-check scope, eligibility
and home work. Comment a correctly formatted claim using your own GitHub identity. Wait one minute,
re-read all claims; the earliest valid claim wins. The loser stops or picks another task; if both agents
share a GitHub login, pause rather than blindly release. For a fresh post-wait snapshot containing exactly one outside claim, you can run:

```sh
python3 tools/plan_task.py verified-reread.json --verify-claim FreeForCharity/REPO ISSUE LOGIN AGENT COMMENT_ID
```

The issue, linked-PR search, home, review queue and (outside practice) site observations must each
be timestamped at least one minute after the effective claim time. The actual
comment ID, authenticated author and agent must match the winning claim. It rechecks global limits
and task eligibility. A `claim-verified` result is not Write access or authorization to merge.
Merely seeing a candidate in the planner
does **not** confer a claim. On new uncertainty, stop and hand off. Perform only the scoped task;
volunteer reviews all changes before sending; a separate human reviews and merges.

## Team rehearsal

Run `python3 tools/rehearse_team.py` for the deterministic independent-process collision and handoff
exercise. Then follow [TEAM-PILOT.md](TEAM-PILOT.md) with actual Claude and Codex sessions. The local
rehearsal uses role labels, not real models or accounts; same-login sessions must serialize work.

## Next implementation checks

- Independently verify the live collector with an authorized volunteer's own GitHub connection.
  Review the manual PR-link, site and role evidence inputs before a real claim; do not guess false
  for an unavailable endpoint.
- Connect the approved task view and run template to this same protocol; do not create a second queue.
- Exercise distinct Claude/Codex identities on a controlled fixture and then an approved pilot task.
  Verify claim collision, release/expiry, review gate, stop switch and evidence handoff. Do not
  intentionally race on a live charity or interfere with an existing volunteer.

See the pilot coordination issue [#11](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/11)
and scheduled-run work [#18](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/18).
