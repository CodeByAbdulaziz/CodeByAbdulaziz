"""Link to the latest change by the owner in each featured public project."""

import json
import re
import textwrap
from datetime import datetime
from html import escape
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from scripts.update_activity import ROOT, USERNAME, atomic_write

PROJECTS = {
    "csv-check": "CSV Check",
    "qarenha": "Qarenha",
    "saudi-retailpulse": "Saudi RetailPulse",
    "smart-energy-monitor": "Smart Energy Monitor",
    "smart-shopping-cart": "Smart Shopping Cart",
    "arabic-receipt-ocr": "Arabic Receipt OCR",
    "codebyabdulaziz.github.io": "Portfolio",
}
START = "<!-- recent-work:start -->"
END = "<!-- recent-work:end -->"


def latest_commit(repo):
    # Use public requests only. Private projects must never appear on the profile.
    url = f"https://api.github.com/repos/{USERNAME}/{repo}/commits?author={USERNAME}&per_page=1"
    request = Request(url, headers={"User-Agent": f"{USERNAME}-profile"})
    try:
        with urlopen(request, timeout=10) as response:
            commits = json.load(response)
    except HTTPError as error:
        if error.code in (404, 409):
            return None
        raise
    return commits[0] if commits else None


def recent_table(commits):
    rows = []
    for repo, entry in commits.items():
        if repo not in PROJECTS or not entry:
            continue
        if (entry.get("author") or {}).get("login") != USERNAME:
            continue
        sha = entry["sha"]
        if not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise ValueError("Invalid commit ID")
        commit = entry["commit"]
        date = datetime.fromisoformat(commit["committer"]["date"].replace("Z", "+00:00"))
        subject = textwrap.shorten(commit["message"].partition("\n")[0], width=95, placeholder="…")
        url = f"https://github.com/{USERNAME}/{repo}/commit/{sha}"
        rows.append((date, PROJECTS[repo], url, escape(subject) or sha[:7]))

    if not rows:
        return ""
    lines = ["<table>", "  <tr><th>Date</th><th>Project</th><th>Change</th></tr>"]
    for date, project, url, subject in sorted(rows, reverse=True)[:3]:
        lines.append(
            f'  <tr><td>{date:%d %b %Y}</td><td>{project}</td>'
            f'<td><a href="{url}">{subject}</a></td></tr>'
        )
    lines.append("</table>")
    return "\n".join(lines)


def replace_section(readme, table):
    if readme.count(START) != 1 or readme.count(END) != 1 or readme.index(END) < readme.index(START):
        raise ValueError("Check the recent work markers in README.md")
    before, _, rest = readme.partition(START)
    return before + START + "\n\n" + table + "\n\n" + END + rest.partition(END)[2]


if __name__ == "__main__":
    path = ROOT / "README.md"
    original = path.read_text(encoding="utf-8")
    try:
        table = recent_table({repo: latest_commit(repo) for repo in PROJECTS})
    except (OSError, ValueError, KeyError) as error:
        print(f"Could not refresh recent work, keeping the last snapshot. {error}")
    else:
        updated = replace_section(original, table)
        if updated != original:
            atomic_write(path, updated)
