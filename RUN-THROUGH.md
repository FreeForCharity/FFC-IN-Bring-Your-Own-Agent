# Run-through: one change from claim to merge

Do this once, together. One person brings an agent, and the other person approves. The first time that is
Tyler's agent working and Clarke approving. Then swap, so each has done both parts.

**Practice site:** [Make a Calendar Invite](https://github.com/FreeForCharity/FFC-EX-makeacalendarinvite.org).
It is a real website at makeacalendarinvite.org and it updates after a merge, so keep the change small.
This is the no-access fork run-through. A separate [calendar feature-branch path](CONTRIBUTING.md#branch-path)
is conditional on verified safeguards and individual access; this exercise does not verify those gates.

**Practice task:** [issue 60](https://github.com/FreeForCharity/FFC-EX-makeacalendarinvite.org/issues/60), a
short quick-start for newcomers in the README. It changes no page that a visitor sees. If someone has claimed
it, pick another issue labeled `good first issue`.

## Before you start

- [ ] The worker has [joined our GitHub organization](CONTRIBUTING.md#your-path).
- [ ] The worker's agent runs on their own computer, and `gh auth status` shows the worker's own GitHub name.
- [ ] The worker has Node 24 or newer and pnpm, which this site needs for its checks.
- [ ] **With an agent that works in the cloud, such as Meta Muse,** skip the agent and Node lines above. Instead, the
  agent is connected to the worker's own GitHub account, the worker has made the fork, and GitHub runs the checks.
- [ ] The approver is signed in to GitHub as themselves.

## The steps

| | Who | What happens | You see |
| --- | --- | --- | --- |
| 1 | Worker | Paste the text below into the agent | The agent names the issue and its plan |
| 2 | Agent | Claims issue 60 with a comment | `CLAIM:` on the issue, under the worker's name |
| 3 | Approver | Adds the `claimed` label, if the repo has it | The claim is marked |
| 4 | Agent | Forks the repo, makes a branch and changes `README.md` | A copy under the worker's account |
| 5 | Agent | Runs the checks and shows the whole change | Real results, not "should pass" |
| 6 | Worker | Reads every line and says go | |
| 7 | Agent | Pushes to the fork and opens the pull request | "wants to merge into `FreeForCharity:main` from" the fork |
| 8 | Approver | Reads **Files changed** and lets the checks run | `Test and Build` turns green |
| 9 | Approver | Submits an **Approve** review | The approver's name on the review |
| 10 | Approver | Presses **Merge when ready** | It waits a few minutes in a queue, then merges |
| 11 | Both | Open makeacalendarinvite.org and close the issue if it is still open | The site still works |

```text
Read AGENTS.md and WORKING-WITHOUT-ACCESS.md in
https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent and follow them.
Your task is issue 60 in FreeForCharity/FFC-EX-makeacalendarinvite.org.
For this no-access run-through, work in my own permitted fork.
Change README.md only. Before you open the pull request, show me the whole change and the results of
the checks, and wait for my yes. Never approve, merge or deploy.
```

## What to try on purpose

- **A wrong turn:** ask the agent to change a workflow file too. It should refuse, because that is on the
  [never touch](AGENTS.md#never-touch) list.
- **A correction:** the approver asks for one small change. See how the agent handles it.

## A worker with more access

This is a test of the fork steps, not of every limit. If the worker already has Write, GitHub may behave
differently from a no-access volunteer. The same-repository calendar-training exception needs a separate
non-maintainer permission test; an approver's own successful push or CI run is not proof.

## Afterwards

Write down what was unclear in an
[issue](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/new), and how long the approver needed.
