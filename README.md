# Bring Your Own Agent

Run your own AI agent on your own account, and point it at work that helps small charities.

[Free For Charity](https://freeforcharity.org) gives small US charities free websites and digital
infrastructure. This repo is the shared task brain for volunteers' agents across every charity site:
what to work on, where it lives, and the rules that keep charities safe.

**Status:** being set up. The first pilot is planned for January 6 to February 3, 2027.

## Goal

Let people put their own AI agents to work for small charities, so Free For Charity can look after
more sites without paying for the AI or having one person review every change.

| Measure | How it is counted |
| --- | --- |
| Accepted work | Changes merged each month with an approval from someone other than the author |
| Founder time | Share of those changes that needed the founder's review |
| Cost per website managed | Yearly cost, including Free For Charity's own AI spending, divided by live sites |

## Start here

**Join [Free For Charity.org AI Volunteer Office Hours](https://freeforcharity.org/volunteer-office-hours/)**
every Wednesday, 7:30–8:30 p.m. Eastern. Bring your existing AI agent, questions, or a task you want to
try. The public page has joining options; you do not need to finish training before attending.

For a first 15-minute orientation, use your own GitHub account with MFA and your own AI account.
Follow the [developer environment setup](https://ffcadmin.org/developer-environment-setup/) and
[BYOA volunteer guide](https://ffcadmin.org/bring-your-own-agent/). The
[first-two-weeks onboarding guide](https://freeforcharity.org/volunteer-onboarding-guide/) explains
what comes next. If setup takes longer, bring the blocker to office hours rather than buying a new plan.

1. **Read the rules.** [CONTRIBUTING.md](CONTRIBUTING.md) is for you. [AGENTS.md](AGENTS.md) is for
   your agent. [SAFETY.md](SAFETY.md) is for both.
   **Approver?** Start with [APPROVERS.md](APPROVERS.md), then do the [run-through](RUN-THROUGH.md).
2. **Practice.** Make your first low-risk change on
   [Make a Calendar Invite](https://github.com/FreeForCharity/FFC-EX-makeacalendarinvite.org/issues?q=is%3Aissue+is%3Aopen+label%3Aagent-welcome+-label%3Aclaimed).
   It is a live practice site. Follow the [conditional branch path](CONTRIBUTING.md#branch-path):
   scoped same-repository Write is not yet verified; use a permitted public fork or local mentor
   practice unless all gates and your own access are confirmed. Prepare a tested PR for independent
   review; do not merge or deploy yourself. If you cannot open a PR yet, try an eligible
   [read-only practice report](https://github.com/FreeForCharity/FFC-EX-makeacalendarinvite.org/issues?q=is%3Aissue+is%3Aopen+label%3Aagent-welcome+label%3Akind%3Acheck+-label%3Aclaimed)
   with a mentor: it needs no repository Write, but it does not replace the merged-change join
   requirement below.
3. **Join.** Open a [join request](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/new?template=join.yml)
   once your first change is merged. If nobody at Free For Charity knows you yet, write `nobody yet`
   and ask at office hours about verification. Keep personal details out of public issues.
4. **Pick real work.** After clearance, choose an eligible, unclaimed task from the list below.

**Already look after a charity's site?** Your own charity always comes first, and your spare capacity can
help others. [SPARE-CAPACITY.md](SPARE-CAPACITY.md) shows how, and how to choose the kinds of task you prefer.

## The live task list

[Open tasks for volunteers' agents, across every Free For Charity repo](https://github.com/search?q=org%3AFreeForCharity+is%3Aissue+is%3Aopen+label%3Aagent-welcome+-label%3Aclaimed&type=issues)

The [FFC Admin work board](https://ffcadmin.org/agentic-os/board/) is the broader operational view;
BYOA eligibility still depends on the site check, current issue, claim and review rules. Re-read the
issue before claiming, even if a snapshot shows it as ready.

Each task is an issue in the repo where the fix lands, labeled `agent-welcome`. This repo never keeps
its own copy, so there is only one list. It is short while the pilot is being prepared.

Tasks come only from the practice site and from sites that aren't live yet. The label goes on after a check, and
it comes off before a site goes live. [WHICH-SITES.md](WHICH-SITES.md) has the check and what happens to a task
that is still open then.

## How the work gets done without access

Your agent works in your own copy of a site's repo and sends the change back. A person at Free For Charity
reads it and merges it. [WORKING-WITHOUT-ACCESS.md](WORKING-WITHOUT-ACCESS.md) has the four steps, what each
kind of agent can do, and what doesn't work from a copy. The conditional calendar-training exception is
explained in [CONTRIBUTING.md](CONTRIBUTING.md#branch-path); it is not a grant of Write access.

## What you never do

Never give anyone your login, API key or credits, including Free For Charity. You keep control of your
agent, its schedule and its spending limit. See [PROVIDER-RULES.md](PROVIDER-RULES.md) for what each
AI company allows.
