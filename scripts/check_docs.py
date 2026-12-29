"""Check that the rule files exist and that every relative link and anchor in them works."""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REQUIRED = [
    "README.md", "AGENTS.md", "CONTRIBUTING.md", "SAFETY.md", "PROVIDER-RULES.md", "VOUCHED.md",
    "SPARE-CAPACITY.md", "APPROVERS.md", "WORKING-WITHOUT-ACCESS.md", "RUN-THROUGH.md",
    "WHICH-SITES.md",
    "LICENSE", ".github/PULL_REQUEST_TEMPLATE.md", ".github/ISSUE_TEMPLATE/agent-task.yml",
    ".github/ISSUE_TEMPLATE/join.yml",
]
LINK = re.compile(r"\]\(([^)\s]+)\)")


def anchors(path):
    found = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            text = re.sub(r"[^\w\- ]", "", line.lstrip("#").strip().lower())
            found.add(text.replace(" ", "-"))
    return found


def problems(root):
    out = [f"missing file: {name}" for name in REQUIRED if not (root / name).is_file()]
    for page in sorted(root.rglob("*.md")):
        if ".git" in page.relative_to(root).parts[:1]:
            continue
        for target in LINK.findall(page.read_text(encoding="utf-8")):
            if re.match(r"[a-z]+:", target):
                continue
            name, _, anchor = target.partition("#")
            linked = (page.parent / name).resolve() if name else page
            where = f"{page.relative_to(root)} -> {target}"
            if not linked.is_file():
                out.append(f"broken link: {where}")
            elif anchor and anchor not in anchors(linked):
                out.append(f"broken anchor: {where}")
    return out


if __name__ == "__main__":
    found = problems(ROOT)
    print("\n".join(found) or "All rule files and links are in place.")
    sys.exit(1 if found else 0)
