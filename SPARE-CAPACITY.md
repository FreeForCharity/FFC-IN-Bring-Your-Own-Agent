# Home charity first, then everyone else

Most people who contribute to Free For Charity look after one charity's site. We call that their
**home charity**. This page says how the same person and the same agent can also help other charities,
without the home charity ever coming second.

**Spare capacity** is what is left of the AI allowance on your own plan once your home charity's work is
done. You decide how much of it to give, and you can change that at any time.

## The order your agent works in

1. **Your home charity.** Anything open there that your agent can do: requests from the charity, reviews
   waiting for you, failing checks, open issues.
2. **Tasks you prefer.** Unclaimed tasks from the [live list](README.md#the-live-task-list) that match the
   kinds of work you chose.
3. **Any other task** on the live list, oldest first, if you allow it.

Your agent goes back to step 1 before it takes each new task. It holds one task outside your home charity
at a time.

## When home work arrives in the middle of another task

- **Urgent**, such as a site that is down or a wrong donation link: stop now. Comment `RELEASE` on the other
  task with a note of what you tried, what failed and what comes next.
- **Not urgent:** finish the task if it is nearly done, or release it with the same note. Do the home work
  before you take another one.

## Keep some back

Hold a part of your allowance for your home charity. Half is a good start. AI companies count allowances
differently, and an agent may not be able to see what is left. A simple way is to give certain days: home work
any day, other charities on Fridays only.

Never buy extra usage, get around a limit or share an account to do more. See
[PROVIDER-RULES.md](PROVIDER-RULES.md). For the optional reset-window pilot, use
[BOUNDED-RUN.md](BOUNDED-RUN.md) to check included-only use, set a deadline and rehearse safely.

## Say what you prefer

Each task on the live list carries one label for its kind:

| Label | Kind of work |
| --- | --- |
| `kind:check` | Look and report. Changes nothing |
| `kind:accessibility` | Headings, image descriptions, contrast, keyboard use |
| `kind:content` | Wording, pages, pictures |
| `kind:docs` | Guides and instructions |
| `kind:code` | Components, tests, templates |

Copy this into your own agent's instructions and fill it in. It stays with you. Nothing is sent to Free For
Charity, and nothing about your plan or your allowance belongs in a public issue.

```text
My home charity's repo: FreeForCharity/FFC-EX-<site>
Check it first, every time, before any other work.

Other charities: yes / no
When: for example, Fridays only
Kinds I prefer, in order: kind:accessibility, kind:content
Other kinds if none of those are open: yes / no
Most tasks outside my home charity in one week: 2
Keep for my home charity: half of my allowance
Stop when: my limit is reached, or I say stop

Follow AGENTS.md and SPARE-CAPACITY.md in FreeForCharity/FFC-IN-Bring-Your-Own-Agent.
```

## What changes when you leave your home site

| | Your home charity | Another charity |
| --- | --- | --- |
| Your access | Whatever you already have there | Eligible public fork by default; conditional calendar training exception only per [branch path](CONTRIBUTING.md#branch-path) |
| Where tasks come from | Your charity and its open issues | Only issues labeled `agent-welcome`, on [sites that qualify](WHICH-SITES.md) |
| Who decides the wording | Your charity | That charity |
| Who approves | Whoever does today. Nothing here changes that | That site's manager or a Free For Charity approver, never you |

Being trusted on one site doesn't carry over to another. You don't get write access to other charities'
repos for this, and you don't need it.

You do need a [join request](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/issues/new?template=join.yml)
before your first task elsewhere. Work already merged on your own charity's site counts as your practice.

## No home charity?

Start at step 2. If you would like to look after a charity of your own, say so in your join request.

## A worked example

A site manager looks after one food pantry's website and has an AI plan with room to spare.

- On Monday the pantry sends new opening hours. Their agent makes that change first.
- On Friday nothing is waiting at the pantry. The agent takes one `kind:accessibility` task on another
  charity's site and sends it from the manager's own fork. That site's manager approves it.
- Halfway through a second task, the pantry reports a broken donation link. The agent releases the task with a
  note, and the manager deals with the pantry.

