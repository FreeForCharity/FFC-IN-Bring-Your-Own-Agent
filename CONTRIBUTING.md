# How to contribute

You bring your own agent and your own account. You stay responsible for what it does.

## Your path

1. **Sign up and join our GitHub organization.** Every volunteer joins, because our shared task list is there, and
   because we give volunteers access by group and GitHub only lets members into a group. If you only look after your
   own charity's site, you don't need to. Sign up on our
   [volunteer form](https://www.zeffy.com/en-US/ticketing/volunteer-with-free-for-charity), which asks for your GitHub username.
   GitHub then emails you an invitation that lasts 7 days. Sign in to GitHub before you open it: a 404 page means you
   are signed out or in another account. If you signed up and nothing came, text Clarke at (520) 222-8104.

   Joining alone doesn't let you change a site. We plan to start new volunteers in a group for charity websites that
   aren't live yet. That group isn't set up yet, so until we tell you that you are in one, work in your own copy of a
   site.
2. **Practice** on [Make a Calendar Invite](https://github.com/FreeForCharity/FFC-EX-makeacalendarinvite.org).
   Finish one task: get a small change merged, or post a report on the task that an
   [approver](#who-approves) accepts there.
3. **Ask for real tasks** with a [join request](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/new?template=join.yml)
   that says who at Free For Charity knows you.
4. **Do real tasks** from the [live list](README.md#the-live-task-list). If you look after a charity's site,
   [that charity comes first](SPARE-CAPACITY.md).

These steps are the start of Free For Charity's [contributor ladder](https://ffcadmin.org/contributor-ladder/), at the Contributor step.

## Each task

1. Claim it, as [AGENTS.md](AGENTS.md#claiming) describes.
2. Let your agent do the work using the [approved branch path](#branch-path).
3. Read the whole change yourself. Run the checks that the issue lists.
4. Open one pull request in the repo where the task lives. Fill in the template.
5. Answer the reviewer yourself. Don't leave your agent to argue.
6. Review someone else's change in return. Your review helps, and an approver still makes the decision.

## Branch path

The only same-repository training exception is
[Make a Calendar Invite](https://github.com/FreeForCharity/FFC-EX-makeacalendarinvite.org).
A verified trainee may use a feature branch there **only after** an organization/repository owner or
trusted maintainer has confirmed the trainee's identity and scoped Write access to that repository,
mandatory independent human review and CI, default-branch protections, workflow/secret and deployment
isolation, and a successful non-maintainer permission test. No automatic or organization-wide Write;
no direct push to main, agent approval, merge or deployment. The safeguards and trainee access are
not yet verified. Do not treat this exception or a green build as an access grant.

If any gate is unverified or the trainee isn't in a group with access, use a permitted
[fork](WORKING-WITHOUT-ACCESS.md) for eligible public tasks or work locally with a mentor.
Outside the exception, forks remain the no-access path for eligible public work. Existing home-charity
permissions and rules are unchanged. A trusted independent maintainer controls review and merging;
training merges also require verified deployment readiness.

## Who approves

| Kind of change | Approver |
| --- | --- |
| Words and pictures on one charity's site | That charity's own site manager, or a Free For Charity approver |
| Everything else open to volunteers, and practice reports | A Free For Charity approver |

The Free For Charity approvers right now are Clarke Moyer (`clarkemoyer`), founder, and Tyler Carlotto
(`Tyler-Carlotto`), secretary. Nobody approves their own work. [APPROVERS.md](APPROVERS.md) describes the role.

## Thanks, not prizes

There are no rewards for each change, because GitHub doesn't allow activity driven by them. Thanks and
volunteer hours are recorded in the usual way.
