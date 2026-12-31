# Proposed maintainer-managed agent swarm

Implementation thread: [#23](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/23); pilot: [#11](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/11).

This draft changes the *coordination* model for the authorized FFC maintainer's own
AI sessions, not GitHub authentication or the volunteer policy. It is not an access
grant or a claim that parallel live execution has been verified. The volunteer
one-person/outside-task limit, calendar training safeguards, site rules, and
independent human approvals remain unchanged. Use the same canonical issue board.

## Operator-managed worker slots

The operator assigns unique agent-instance IDs (for example, `claude-work` and
`codex-dotty`) and unique run IDs for each active session. Multiple workers can
authenticate as the same maintainer through their own existing authorized connections.
The IDs distinguish work ownership; they do not isolate permissions, prove who
actually ran the code, or constitute independent human review. Do not share or
copy credentials. Confirm the real identity and scope of each connection separately.

For this experimental mode, the operator provides a private, freshly verified
roster, explicit bounded public issue scope, maximum parallel slots, complete source
claim/PR inventory, and included-only/stop checks. An agent cannot grant itself a
slot or decide that an issue is authorized just because someone commented on it.
Keep admin-only and blocked work out. A maintainer with actual access can approve
eligible ordinary backlog work for the pilot; the volunteer lane remains separate.

## Claim and release

The operator must first approve this protocol; don't post live experimental claims
until the applicable repo's reviewed rules recognize it. On the approved issue:

- `SWARM-CLAIM: claude-work r1`
- `SWARM-CLAIM: codex-dotty r2`

Read complete source comments and open PR evidence, post only your own claim and
wait a full minute. Re-read. The actual GitHub comment author, effective server
timestamp (last edit), and ID identify the first claim. The agent/run fields
distinguish the logical worker. A losing worker releases **only its own exact
claim ID**, for example `SWARM-RELEASE: codex-dotty r2 102`; then selects another
issue. A bare login-only release or mixed legacy claim history is ambiguous and
requires operator adjudication. Claims expire after 48 hours absent a linked PR;
stop on stale runs or duplicate active claims under one slot.

Separate branches/worktrees: `swarm/claude-work/r1/issue-1`,
`swarm/codex-dotty/r2/issue-2` (synthetic examples). One issue and PR per slot.
Record exact claim link, branch, PR, tested head, and result. Independent human
review and required checks still control merge. After completion, release and
re-read the canonical queue. No direct main push or agent merge.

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
python3 tools/maintainer_swarm.py private-observed-snapshot.json claude-work r1
python3 tools/maintainer_swarm.py private-observed-snapshot.json claude-work r1 --verify FreeForCharity/APPROVED-REPO 123 456
```

The tests exercise the expected snapshot schema and synthetic race. Next, verify
the actual roster and inventory collection procedure, run separate actual Claude
and Codex sessions against one reviewed revision, then authorize a limited
real paired task test. Keep volunteer behavior tested separately; the old
same-login serial restriction still applies to that lane.
