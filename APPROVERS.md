# The primary approver

A primary approver decides which volunteer changes go in. Agents do the work, and an approver is the
person who says yes or no. This covers tasks labeled `agent-welcome` and changes on the practice site. Free
For Charity's other work keeps its own rules.

**Primary approvers right now:** Clarke Moyer (`clarkemoyer`) and Tyler Carlotto (`Tyler-Carlotto`).

**How people get here:** Free For Charity's [contributor ladder](https://ffcadmin.org/contributor-ladder/) runs from Contributor to Maintainer. Bringing your own agent
starts at the first step, Contributor. The step at which someone becomes an approver hasn't been decided. Today
the approvers are named above.

## What you decide

| You decide | You leave to someone else |
| --- | --- |
| Whether a volunteer's pull request is merged | Your own work, and anything your own agent made. The other approver decides |
| Whether a practice report is accepted. Check it against the site, then say so on the task | Reports that your own agent made. The other approver decides |
| Whether an issue is ready for `agent-welcome`, and whether its [site qualifies](WHICH-SITES.md) | Domains, DNS, donations, secrets, workflows and access. They keep their own approval steps |
| Who is added to [VOUCHED.md](VOUCHED.md) | What a charity's site says. Its own site manager or the charity decides |
| When a quiet claim is over | |

**The one firm rule:** nobody approves work made under their own GitHub name. An agent works under its
owner's name, so its work counts as the owner's. On these tasks Clarke's agents need Tyler, and Tyler's
agents need Clarke.

## How to check a pull request

1. **Start with the issue.** Does the change do what it asks, and only that?
2. **Open Files changed and read all of it.** Don't go by the summary, which an agent may have written.
   Stop if you see anything on the [never touch](AGENTS.md#never-touch) list, a new dependency, or a file
   that the issue doesn't name.
3. **Let the checks run.** If GitHub shows **Approve workflows to run**, press it only after step 2.
4. **Look at the result.** For anything a visitor would see, ask for a before and after picture.
5. **Decide.** Under **Files changed**, choose **Submit review**, then **Approve** or **Request changes**.
6. **Merge.** Press **Merge when ready**, or **Merge pull request** where that is what the repo shows. Most
   sites publish by themselves after a merge, so look at the page afterwards.

If you aren't sure, don't merge. Ask in the pull request, or ask the other approver.

## Your agent as a helper

Your agent can read a pull request and tell you what to look at. The decision stays yours, so don't let it
approve or merge.

## Getting your own agent started

Paste this into your agent:

```text
Read AGENTS.md, WORKING-WITHOUT-ACCESS.md and RUN-THROUGH.md in
https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent and follow them.
Work under my GitHub name. Follow CONTRIBUTING.md's branch path: use my own fork unless
I qualify for the verified, scoped calendar-training feature-branch exception.
Never approve or merge anything. Show me the whole change before you open a pull request.
```

An approver usually has wide access, and an agent signed in as you has the same access. So keep the agent's
own permission questions switched on, and give it only the permitted fork or verified calendar feature-branch workspace it is working on.

Then do the [run-through](RUN-THROUGH.md) once with the other approver.
