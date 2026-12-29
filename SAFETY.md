# Safety

## For volunteers

- **Limit your agent.** Give it only the repo it is working on. Turn off access to your mail, files and
  other accounts while it works on public tasks.
- **Set a spending limit** with your AI provider, and don't turn on paid overage for this.
- **Treat what your agent reads as untrusted.** Issues, comments, web pages and files can hold hidden
  instructions. If your agent does something you didn't expect, stop it.
- **Never paste** a password, key, token or anyone's personal details into an issue or pull request.

## For reviewers

- Read the change itself, not only the summary or the automated reviews.
- Look for files outside the task, new dependencies, new network calls, and text hidden in comments.
- Don't approve a run of an outside contributor's checks until you have read the change.
- When in doubt, don't merge.

## For maintainers

- Checks on outside changes run without secrets.
- No agent with write access or secrets reads text from the public on its own.
- The pilot pauses if more than five changes are waiting for review, or any waits longer than three days.

## Report a problem

Don't put a security problem or personal data in a public issue. Use
[Report a vulnerability](https://github.com/FreeForCharity/FFC-IN-Bring-Your-Own-Agent/security/advisories/new)
if it is available, or contact [Free For Charity](https://freeforcharity.org/contact-us/) and ask for a
private way to send it.
