# Design: a volunteer group that leaves when a site goes live

**Status: chosen in outline, not set up.** On January 2, 2027 the founder decided that new volunteers will start in a
new group for sites that are still at a GitHub Pages address and aren't live. No group exists, nobody has been given
access, and nothing here runs yet. The plan for setting it up, and the access it gives, is in
[issue 2190](https://github.com/FreeForCharity/FFC-Cloudflare-Automation/issues/2190), which still needs approval.
Where this page differs from that plan once it is approved, the plan wins.

This page covers other sites that aren't live, not the separate conditional
[calendar-training exception](../CONTRIBUTING.md#branch-path), whose safeguards and individual access
are not yet verified.

## The idea

One group of volunteers gets access to the repos of sites that aren't live. When a site goes live, the group
comes off that repo. From then on volunteers work there from [their own copies](../WORKING-WITHOUT-ACCESS.md).

## Where this fits on the contributor ladder

Free For Charity already has a [contributor ladder](https://ffcadmin.org/contributor-ladder/): Contributor, Unpaid Intern, Paid Intern, Mentor, Maintainer. This design
uses those steps and doesn't add a second ladder.

It differs in one place. The ladder names write access only at Maintainer. Here it could come earlier, but only on
sites that aren't live, and only until they go live. New volunteers start in the group. Which step makes someone
an approver is still to be decided.

## What access is needed for what

| Work | No access, with a fork | Triage | Write |
| --- | --- | --- | --- |
| Gap checks, research, side by side | Yes | Yes | Yes |
| Send a change | Yes | Yes | Yes |
| Add labels, assign, close issues | No | Yes | Yes |
| Push branches to the repo itself | No | No | Yes |
| Merge | No | No | Yes |
| Start or edit workflows, and reach stored secrets | No | No | Yes |

The roles are described in
[GitHub's table](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization).
GitHub also says that anyone with write access
[can read every secret set up in that repo](https://docs.github.com/en/actions/reference/security/secure-use).

**Recommendation:** start the group with **triage**. The first kinds of work need nothing more, and volunteers
could claim with labels. Add write only when the locks below are in place and people have asked for it.

## Before anyone gets write access

- [ ] No stored secret is available to the repos in the group, organization secrets included. Anything a deploy
      needs sits behind an environment that waits for a named person.
- [ ] Merging to `main` needs one approval from someone other than the author.
- [ ] Changes to workflows, `CNAME` and the site's address need an approver.
- [ ] Workflows get a read-only GitHub token unless one says otherwise.
- [ ] Each person joins by name, with two-step sign-in on.

## How a repo gets the group, and how it loses it

**Added** by a workflow that a person approves. It runs the [not-live check](../WHICH-SITES.md) first and refuses
when any part fails or can't be read.

**Removed** at three points, because a site can go live in more than one way:

1. **Before the last comparison.** This is the main one. Removing the group only just before the switch would be
   too late: a change merged after the comparison would go live unseen.
2. **At the switch.** The go-live workflow already has a safety check that runs before anyone is asked to
   approve. It would also ask GitHub which groups have access, and refuse to go on while the volunteer group is
   listed or if GitHub gives no clear answer.
3. **Every day.** A job runs the not-live check on every repo the group has. If a site is live or the answer is
   unclear, it removes the group first and tells an approver after.

**Confirmed** by reading the repo's group list back from GitHub after the removal. A finished run isn't proof.

## What removal doesn't do by itself

- **Direct access and other groups stay.** Someone added to the repo by name keeps that. The switch check lists
  everyone who still has write access, so a person can decide.
- **The site's own builder or manager stays.** They were given that charity to look after.
- **Branches stay in the repo.** Merge or close them, then delete what is left.
- **Open claims** are settled as [WHICH-SITES.md](../WHICH-SITES.md#when-a-site-goes-live) says.
- **What was merged earlier goes live.** The last comparison therefore also reads the list of every file that
  volunteers changed.

If a switch is undone, the group doesn't come back by itself. A person adds it again.

## Trying it

1. Agree on the role and on who is in the group.
2. Build the not-live check and the daily job, and let them only report for a week.
3. Add the group to one site that is far from going live.
4. Take that site through its switch, and confirm each of the three removals before a second site joins.
