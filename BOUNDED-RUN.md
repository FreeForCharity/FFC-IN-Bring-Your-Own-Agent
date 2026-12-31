# Give unused AI time without giving credentials

Pilot procedure for [bounded scheduled work (#18)](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/18).
This is an optional, volunteer-owned run, not a donation of account credits. Start with one
small read-only rehearsal. Follow [AGENTS.md](AGENTS.md), [SPARE-CAPACITY.md](SPARE-CAPACITY.md),
[PROVIDER-RULES.md](PROVIDER-RULES.md) and [CONTRIBUTING.md](CONTRIBUTING.md). This procedure
does not grant access, change the human review requirement or allow publishing without review.

## Before scheduling

1. On your own account, check the actual weekly reset time and remaining **included** allowance.
   Some plans also have a shorter session limit; both may restrict a run. Do not assume every
   plan has a five-hour limit, or that a five-hour reset is the weekly reset.
2. Confirm with your plan or workspace administrator that paid fallback, auto-reload and API
   billing cannot be used by the run. If you cannot establish an included-only boundary,
   **do not enable unattended work**. A prompt alone is not a billing circuit breaker.
3. Pick a start at most five hours before the observed weekly reset, a stop no later than the
   reset, and a small pass cap. Reserve at least ten minutes for a handoff before the deadline.
   A delayed wake is not permission to extend the window; no work after the recorded reset.
4. Confirm that you have no other active outside claim/PR or simultaneous run under your login.
   Check home charity work and the pilot review backlog before any task. Shared-login Claude and
   Codex sessions use one worker and a read-only partner, never two identities.
5. Use the narrowest authorized connection and isolated local workspace; do not paste tokens
   into prompts, config, logs or public GitHub comments. A mentor can help with local practice
   when GitHub access or billing safeguards are uncertain.

## Setup options and limitations (checked December 31, 2026)

- **Claude Code:** [Cloud scheduled tasks](https://code.claude.com/docs/en/routines) describes
  fixed-time/recurring/one-off cloud tasks, with availability dependent on account and org policy.
  Use a one-off test at the reset-relative time you calculate yourself; inspect the run before
  enabling recurring work. [Usage limits](https://support.claude.com/en/articles/11647753-how-do-usage-and-length-limits-work)
  describes session and weekly limits; [usage credits](https://support.claude.com/en/articles/12429409-manage-usage-credits-for-paid-claude-plans)
  explains the paid fallback. [Claude Code subscription guidance](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan)
  warns that API-key authentication can incur API charges instead of subscription usage.
- **ChatGPT/Codex:** [Scheduled tasks](https://learn.chatgpt.com/docs/automations) documents
  web and desktop scheduling; the CLI is not the management interface. For a local-project
  task, use a separate worktree and leave the desktop computer/app available. Web runs depend
  on their own connected tools. [Usage limits](https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits)
  and [rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business)
  describe plan/workspace variation and additional purchased-credit usage.
- **Manual fallback:** if scheduling, billing control, exact reset or access cannot be verified,
  do not schedule it. Choose a short supervised local session when you can monitor usage,
  with no paid fallback. If even included-only use cannot be confirmed, stop.

The cited documents describe scheduling by time/cadence/event and account usage limits.
We did not verify a native trigger that follows the changing weekly reset or a common API for
the remaining included balance. Do not assume one exists. Recheck the next reset and scheduler
time zone each cycle (including daylight saving changes); do not auto-roll an expired window.
No volunteer's actual scheduler, billing control, reset, or account access was exercised in this pilot.

## Local eligibility check (optional, no provider calls)

`tools/run_window.py` is a small Python 3 read-only time/control gate. It does **not** start or
terminate an agent, read provider usage or authenticate, enforce billing, claim issues, or write
GitHub. It returns `preflight-only` and a local maximum work duration or `stop` (exit 2).
Keep this JSON in a **private local temp file**, outside the repository. The following is synthetic;
replace the values only with your own verified observations. Never commit your config.

```json
{
  "version": 1,
  "opted_in": true,
  "included_only_verified": true,
  "included_limit_available": true,
  "stop_requested": false,
  "other_run_active": false,
  "checked_at": "2026-12-31T04:00:00Z",
  "weekly_reset_at": "2026-12-31T09:00:00Z",
  "volunteer_stop_at": "2026-12-31T08:45:00Z",
  "max_pass_seconds": 1800
}
```

```sh
python3 tools/run_window.py /path/to/private-window.json
python3 -m unittest discover -s tests -p 'test_run_window.py' -v
```

An old fixture stops on the real clock; for local testing only use `--now` and the synthetic
timestamp. During real work always use the real clock. All control evidence must be freshly
observed within five minutes; unknown values or an active run stop the gate. Maximum per-pass
budget is 30 minutes, capped again by the earlier reset/volunteer deadline less ten minutes.
It is a conservative pilot timing guard, not a replacement for a provider-side spending limit
or an external process timeout. A scheduled model may run longer than requested. Do not enable
unattended work if you cannot bound it with the provider's own controls.

## Portable saved prompt

Use this in your own explicitly authorized schedule only **after** testing it manually. Set your
actual end time privately, never in an issue. First use read-only mode; a later volunteer-approved
write run must satisfy the same claim, scope, review and branch-path rules.

```text
Run one bounded BYOA preflight pass, maximum 30 minutes and never past my private stop
time minus a ten-minute handoff reserve. No paid usage, purchased credits, API key,
resets, shared credentials, or account/permission changes. Stop if my included-only
limit or current reset/window is unknown, reached or stale, I say stop, or another
run is active. Never extend or retry after a limit.
Follow the current reviewed BYOA AGENTS.md, CONTRIBUTING.md, SAFETY.md and
SPARE-CAPACITY.md. Home charity first. Use the existing canonical GitHub issue list,
not a new board. Check the one-claim/one-open-PR rule and the pilot pause limits.
Read the eligible source issue, current claims and PRs; stop if any gate is unknown.
In preflight mode return only a private proposed task, evidence and intended tests.
Do NOT claim, change files, submit, approve or merge in preflight mode.
In a separately approved work run, use exactly one eligible claim and one tiny task;
stop on ambiguity, review whole diff with the volunteer before submitting a PR, and
leave independent human approval and merge to the authorized maintainer.
At end, record attempted / failed / next, actual links and tests, and whether a
claim remains. Never post account details, allowance amounts, reset times or secrets.
```

Review the first run manually; disable a schedule if it unexpectedly uses paid capacity,
runs outside the window, repeats an active claim, or cannot obtain evidence. No automatic
retry of a stopped run. The next cycle starts from fresh facts only, not an old task list.
