# Proposed maintainer-managed agent swarm

Implementation thread: [#23](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/23); pilot: [#11](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/11).

This draft changes the *coordination* model for the authorized FFC maintainer's own
AI sessions, not GitHub authentication or the volunteer policy. It is not an access
grant or a claim that parallel live execution has been verified. The volunteer
one-person/outside-task limit, calendar training safeguards, site rules, and
independent human approvals remain unchanged. Use the same canonical issue board.

## Operator-managed worker slots

The operator assigns unique agent-instance IDs (for example, `claude-duet` and
`chatgpt-dottie`) and unique run IDs for each active session. Multiple workers can
authenticate as the same maintainer through their own existing authorized connections.
The IDs distinguish work ownership; they do not isolate permissions, prove who
actually ran the code, or constitute independent human review. Do not share or
copy credentials. Confirm the real identity and scope of each connection separately.

For this experimental mode, the operator provides a private, freshly verified
roster, explicit bounded public issue scope, maximum parallel slots, complete source
claim/PR inventory, and included-only/stop checks. An agent cannot grant itself a
slot or decide that an issue is authorized just because someone commented on it.
Keep admin-only, blocked, needs-Clarke and other actors’ reserved work out. A maintainer with actual access can approve
eligible ordinary backlog work for the pilot; the volunteer lane remains separate.

## Claim and release

Reuse the established FFC maintainer comment format instead of inventing a parallel
SWARM syntax. The public [Cloudflare automation rules](https://github.com/FreeForCharity/FFC-Cloudflare-Automation/blob/main/AGENTS.md)
already define `CLAIM: <actor> <planned-branch> <UTC timestamp>` because the shared
login does not identify a worker. Local repository rules remain authoritative;
this is a proposed compatible convention for the BYOA maintainer pilot, not an
org-wide replacement. The operator and reviewers must confirm the target repo
allows this protocol before live claims.

On two synthetic issues, the same authenticated GitHub principal can post:

- `CLAIM: claude-duet agent/claude-duet/issue-1-r1 2026-12-31T12:00:00Z`
- `CLAIM: chatgpt-dottie agent/chatgpt-dottie/issue-2-r2 2026-12-31T12:00:00Z`

The planned branch is unique per worker/session; the pilot uses
`agent/<actor>/issue-<number>-<unique-run>`. Read complete source comments and
linked PR evidence, post only your own claim, wait a full minute and re-read.
Use actual GitHub comment author and server metadata, not the body clock.
The lowest live comment ID wins. If both workers choose the same issue, the
loser releases **only its own exact claim comment ID**, for example
`RELEASE: chatgpt-dottie 102 lost the claim`, then chooses another issue.
A normal release is `RELEASE: <actor> <claim-id> <UTC timestamp>` followed by
nonempty Tried, Failed, and Next lines. `CONTINUE: <actor> <claim-id>` and
`STUCK: <actor> <claim-id>` preserve a live lease for this exact claimant;
an expired lease cannot be continued. An edited claim, ambiguous login-only
release, or mixed volunteer claim history stops for operator reconciliation.
Claims expire after 48 hours without the claimant's activity unless an open
linked PR remains; do not take over that PR. No auto-takeover with another
session's branch or claim. Never edit or delete protocol comments.

Separate branches/worktrees, one issue and PR per agent slot. Record the exact
claim link, branch, PR, tested head and result. Independent human review and
required checks still control merge. Release and re-read the source queue at
completion. No direct main push or agent merge.

## Prototype and limits

`tools/maintainer_swarm.py` is a read-only planner on an explicitly trusted
evidence snapshot, not a broker or actual claim API. It returns a candidate,
a targeted losing-claim release proposal, or a claim verification result, all with
`may_write: false`. The tests use a fictitious owner, clock and issue IDs. Operator
and inventory attestations must be independently verified in actual use; the
script cannot authenticate a slot, enforce billing, discover complete live
inventory, or prevent two processes from copying the same run ID. Duplicate
claims can be detected only once their source comments are visible. Never treat
an arbitrary JSON file as authority to write.

```sh
python3 -m unittest discover -s tests -p 'test_maintainer_swarm.py' -v
python3 tools/maintainer_swarm.py private-observed-snapshot.json claude-duet r1
python3 tools/maintainer_swarm.py private-observed-snapshot.json claude-duet r1 --verify FreeForCharity/APPROVED-REPO 123 456
```

The tests exercise the expected snapshot schema and synthetic race. Next, verify
the actual roster and inventory collection procedure, run separate actual Claude
and Codex sessions against one reviewed revision, then authorize a limited
real paired task test. Keep volunteer behavior tested separately; the old
same-login serial restriction still applies to that lane.
