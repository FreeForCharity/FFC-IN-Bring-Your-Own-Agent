# Working on a charity's site without access to it

First [join our GitHub organization](CONTRIBUTING.md#your-path), as every volunteer does. We give
volunteers access by group, and GitHub only lets members into a group.

Until you are in a group for a site, you can still help with it. Your agent works in a **fork**, which is your own copy, and
sends the change back as a pull request. Every public Free For Charity repo allowed forks when this was
checked on December 29, 2026.

## The four steps

1. **Claim.** Comment on the issue in the charity's own repo, as [AGENTS.md](AGENTS.md#claiming) says.
2. **Copy.** Fork that repo to your own GitHub account and make a branch there.
3. **Send.** Push to your fork, then open a pull request from your branch to the charity's `main` branch.
   Leave **Allow edits by maintainers** ticked, so an approver can fix something small.
4. **Wait for a person.** An [approver](APPROVERS.md) reads it and merges it. You can't merge it yourself.

With GitHub's own command line tool:

```bash
gh issue comment <number> --repo FreeForCharity/<repo> --body "CLAIM: <GitHub name> with <agent>, <UTC time>"
gh repo fork FreeForCharity/<repo> --clone
cd <repo>
git switch -c <short-name>
# make the change, run the checks the issue lists, commit
git push -u origin <short-name>
gh pr create --repo FreeForCharity/<repo> --base main
```

## What each agent can do

The surest way is an agent **on your own computer**, with `gh` signed in as you. It can do all four steps.
An agent in the cloud may only do some of them, and you do the rest by hand.

| Agent | On your computer | In the cloud |
| --- | --- | --- |
| Claude Code | All four steps through `gh` | It works with the repos you attach, and [`gh pr` and `gh issue` don't work there](https://code.claude.com/docs/en/cloud-environments#github-proxy). Start it on your fork, then post the claim and open the pull request yourself if it can't |
| Codex | All four steps through `gh` | A user reports that its GitHub plugin [can't make a fork](https://github.com/openai/codex/issues/65441) but can use one that exists. Make the fork yourself first |
| GitHub Copilot | Through `gh` in its command line version | Its cloud agent [needs write access](https://docs.github.com/en/copilot/concepts/agents/cloud-agent/risks-and-mitigations), so run it in your own fork |
| Google Gemini, in Antigravity | Through `gh` in its terminal | Not confirmed yet. Do the claim and the pull request by hand |
| Meta Muse | You use it from its app or the web, not through `gh`. See the next column | It makes branches, issues and pull requests through [Meta's GitHub app](https://github.com/apps/meta-muse-ai), and has on Free For Charity's own sites. Make the fork yourself first and connect Muse to it. If it can't claim the task or open the pull request from a fork, do that step by hand. The [Muse guide](https://ffcadmin.org/guides/meta-muse/#first-task) has the steps |
| Grok and others | Any agent that can run `gh` | Not confirmed yet. Do the claim and the pull request by hand |

This comes from each company's pages, public reports and our own use. Nobody has tested the fork steps here
yet, so correct it when you find something different.

**Doing a step by hand:** post the claim as a comment on the issue. For the pull request, open your fork on
GitHub and press **Contribute**, then **Open pull request**.

**Only have a phone?** Pick a read-only practice task, which needs no fork. For a change, GitHub says its
[phone app](https://github.com/mobile) [can make a fork](https://github.blog/changelog/2024-12-11-now-you-can-fork-public-repositories-on-github-mobile/).
Nobody here has tested that yet. If it doesn't work, make the fork on a computer.

**Tokens:** GitHub's newer "fine-grained" tokens
[can't be used for public repos where you aren't a member](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens).
Signing in with `gh auth login` avoids that. Keep any token on your own computer and never paste it anywhere.

## What doesn't work from a fork

| What | What happens instead |
| --- | --- |
| Secrets and keys | Checks from a fork [get none](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), and their GitHub token can only read. That is on purpose |
| Checks on your first change | They may [wait until a person with write access starts them](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository). It isn't a failure |
| Labels and assigning | You need [more access](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization) for those. Your comment is the claim, and an approver adds `claimed` |
| A preview web address | Most sites publish only after a merge. Run the site on your computer and add pictures to the pull request |
| New comparison pictures for a site's visual tests | A maintainer makes them. Say in the pull request that you need them |

If an issue mentions a same-repository branch or separately granted Write, follow the
[branch path](CONTRIBUTING.md#branch-path). Only the calendar-training exception can use a same-repository
feature branch after all gates and individual access are verified. Until then, this permitted-fork path
or local practice with a mentor is the fallback; do not seek or assume broader access.

## Who may merge

A [primary approver](APPROVERS.md), or that charity's own site manager for its words and pictures. Never the
person whose agent made the change, even if they have the access. This is about volunteers'
changes. A site manager still merges their own changes to their own charity's site.

## When a claim goes quiet

- **No pull request after 48 hours:** the claim is over and anyone may take the task.
- **A pull request with no answer for 7 days:** an approver asks once in the pull request. After 2 more days
  they close it and the task is free again. The work stays in the fork, so nothing is lost.
- **You have to stop:** comment `RELEASE` with what you tried, what failed and what comes next.
