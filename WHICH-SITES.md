# Which sites the tasks come from

Tasks for volunteers' agents come from two places only:

1. **The practice site,** [Make a Calendar Invite](https://github.com/FreeForCharity/FFC-EX-makeacalendarinvite.org).
   It is online, and it is there to learn on.
2. **Sites that aren't live yet.** Free For Charity is still building them, so the charity's visitors see
   nothing change. They sit at a `freeforcharity.github.io` or `staging.` address.

This doesn't change your **home charity**. If you already look after a site, live or not, you go on as before.

## Good work for a site that isn't live

- **Gap check:** what does the current website have that the new one doesn't?
- **Research:** find a missing public fact, with a link to where it came from.
- **Side by side:** compare the current website with the new one, page by page, on a computer and on a phone.
  Report each difference with a picture.

All three end in a comment on the issue, so they need no access at all. Open the charity's current website one
page at a time, and never send its forms.

## How we know that a site isn't live

**All of these must be true on the day the label goes on:**

- The charity's own address doesn't lead to GitHub. The hub's
  [read-only check](https://github.com/FreeForCharity/FFC-Cloudflare-Automation/actions/workflows/121-fleet-cutover-preflight.yml)
  shows this under "Apex serves", and `www` is the same.
- The repo has no `public/CNAME` file, or that file names a `staging.` address.
- The new site opens at its GitHub or staging address and doesn't forward to the charity's own address.
- No switch to the charity's address is under way or planned that day.

**If one of them is unclear, treat the site as live.** One sign alone isn't enough. A spreadsheet can be a week
old, and a file can be missing from a site that is already online. A site whose GitHub address is the only one
the charity gives people also counts as live.

## When a site goes live

A task still open when its site is about to switch is settled first:

| The task is | What happens |
| --- | --- |
| Open, nobody has claimed it | `agent-welcome` comes off. The issue stays for that site's manager |
| Claimed, no pull request yet | An approver asks for `RELEASE` with a note of what was found |
| A pull request is open | An approver merges it before the last comparison of the old and new site, or closes it and says why |

After that, nothing new is taken there. The label comes off **before** the last comparison, so that everything
that goes live has been looked at.
