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
  explicit no linked open PR, and explicit review/scope verification. A label alone is insufficient.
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

The re-read must be timestamped at least one minute after the effective claim time, and the actual
comment ID, authenticated author and agent must match the winning claim. It rechecks global limits
and task eligibility. A `claim-verified` result is not Write access or authorization to merge.
Merely seeing a candidate in the planner
does **not** confer a claim. On new uncertainty, stop and hand off. Perform only the scoped task;
volunteer reviews all changes before sending; a separate human reviews and merges.

## Next implementation checks

- Build a read-only GitHub facts adapter using the volunteer's own authorized connection, with
  complete pagination, claim normalization, PR-link checks, verified site evidence and no logged
  credentials. Do not guess false for an unavailable endpoint.
- Connect the approved task view and run template to this same protocol; do not create a second queue.
- Exercise distinct Claude/Codex identities on a controlled fixture and then an approved pilot task.
  Verify claim collision, release/expiry, review gate, stop switch and evidence handoff. Do not
  intentionally race on a live charity or interfere with an existing volunteer.

See the pilot coordination issue [#11](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/11)
and scheduled-run work [#18](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/18).
