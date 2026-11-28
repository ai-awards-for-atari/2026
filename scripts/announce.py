#!/usr/bin/env python3
"""Open and close voting, and tell the subscribers.

- Before voting opens and after it closes, every entry is locked (nobody can 👍 or comment).
  While voting is open, every entry is unlocked.
- Posts the "voting is open" and "last day" notes on the announcement issue. Everyone who
  subscribed to that issue gets an email from GitHub. Each note is posted once (hidden marker).
Runs from .github/workflows/announce.yml.
"""
import os
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_awards, now_utc, rest, ts  # noqa: E402


def notes(awards, site, entries_url):
    opens, closes = ts(awards["voting_opens"]), ts(awards["voting_closes"])
    return [
        ("voting-open", opens,
         "🗳️ **Voting is open!** It closes December 23, 2026 at 23:59:59 PT.\n\n"
         f"- See every entry and the standings: {site}\n"
         f"- Play the games, then click 👍 on the first post of your favourite in each category: {entries_url}\n"
         "- One vote per GitHub account in each category. Your newest 👍 in a category is your vote. "
         "A 👍 given before voting opened does not count: remove it and give it again."),
        ("last-day", closes - timedelta(days=1),
         "⏰ **Last day to vote.** Voting closes tonight, December 23, 2026 at 23:59:59 PT.\n\n"
         f"- Entries: {entries_url}\n- Standings: {site}"),
    ]


def lock_plan(entries, awards, now):
    """entries: [(number, locked)] -> [(number, "lock" | "unlock")]."""
    voting = ts(awards["voting_opens"]) <= now <= ts(awards["voting_closes"])
    return [(n, "unlock" if voting else "lock") for n, locked in entries if locked == voting]


def entry_issues(repo):
    out, page = [], 1
    while True:
        batch = rest("GET", f"/repos/{repo}/issues?labels=entry&state=open&per_page=100&page={page}")
        out += [(i["number"], i["locked"]) for i in batch]
        if len(batch) < 100:
            return out
        page += 1


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    awards = load_awards()
    now = now_utc()
    owner, name = repo.split("/")
    site = f"https://{owner}.github.io/{name}/"
    entries_url = f"https://github.com/{repo}/issues?q=is%3Aissue+is%3Aopen+label%3Aentry"
    for n, action in lock_plan(entry_issues(repo), awards, now):
        rest("PUT" if action == "lock" else "DELETE", f"/repos/{repo}/issues/{n}/lock", {} if action == "lock" else None)
        print(f"{action}ed #{n}")
    issues = rest("GET", f"/repos/{repo}/issues?labels=announcement&state=open&per_page=5")
    if not issues:
        print("no open issue with the announcement label")
        return
    n = issues[0]["number"]
    posted = " ".join(c.get("body") or "" for c in rest("GET", f"/repos/{repo}/issues/{n}/comments?per_page=100"))
    for key, when, text in notes(awards, site, entries_url):
        marker = f"<!-- announce:{key} -->"
        if now >= when and marker not in posted:
            rest("POST", f"/repos/{repo}/issues/{n}/comments", {"body": f"{marker}\n{text}"})
            print(f"posted {key} on #{n}")
            return  # one note per run


if __name__ == "__main__":
    main()
