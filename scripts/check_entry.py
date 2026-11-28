#!/usr/bin/env python3
"""Check a new or edited entry issue, then label it and reply.

Runs from .github/workflows/entry.yml. The decision is in evaluate(), which has no
network calls, so tests can call it directly.
"""
import json
import os
import re
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ai_label, list_entries, load_awards, norm, now_utc, parse_form, rest, ts  # noqa: E402

MARK = "<!-- open-homebrew-awards:check -->"
DEV_MARK = re.compile(r"<!-- dev:([A-Za-z0-9-]{1,39}) -->")
NOMINATE = "I am nominating"
VOTE_HELP = ("**Voting opens when entries close: December 15, 2026 at 00:00 PT (the end of December 14), "
             "and closes December 23, 2026 at 23:59:59 PT.** Then, to vote for this entry, click 👍 on the "
             "first post of this issue. A 👍 given before voting opens does not count. Each GitHub account "
             "has one vote in each category; if you 👍 more than one entry in a category, only your newest "
             "👍 counts.\n\n🔒 Until voting opens, this entry is locked: nobody can 👍 or comment yet. "
             "To get an email when voting opens, subscribe to the pinned announcement issue. "
             "To change this entry before then, use the **Developer request** form.")


def evaluate(issue: dict, awards: dict, now, existing=()) -> dict:
    """Return {'add': [...], 'remove': [...], 'comment': str|None, 'close': bool}.

    existing: the other entries on the ballot, [{number, game, category}], for the duplicate check.
    """
    labels = {l["name"] for l in issue.get("labels", [])}
    created = ts(issue["created_at"])
    close_at = ts(awards["submissions_close"])
    by_name = {c["name"]: c["slug"] for c in awards["categories"]}
    f = parse_form(issue.get("body") or "")
    out = {"add": [], "remove": [], "comment": None, "close": False, "lock": False}

    if created > close_at:
        out.update(add=["late"], remove=["entry-pending"], close=True, comment=(
            "Entries closed on December 14, 2026 at 23:59:59 PT, so this entry is not on the ballot."))
        return out

    if "entry" in labels:
        # Already accepted. The category is locked so votes stay with the right category.
        old = next((l for l in labels if l.startswith("cat:")), None)
        new = by_name.get(f.get("Category", ""))
        if old and new and f"cat:{new}" != old:
            out["comment"] = (
                "The category of an accepted entry cannot change, because votes are counted "
                f"in its category. This entry stays in `{old}`. To enter another category, open a new entry.")
        new_ai = ai_label(f.get("AI use", ""))
        old_ai = next((l for l in labels if l.startswith("ai:")), None)
        if new_ai and new_ai != old_ai and "ai-confirmed" not in labels:  # the developer's word wins
            out["add"].append(new_ai)
            if old_ai:
                out["remove"].append(old_ai)
        return out

    if now > close_at:
        out["comment"] = "Entries are closed. This entry was not fixed in time, so it is not on the ballot."
        out["close"] = True
        return out

    problems = []
    slug = by_name.get(f.get("Category", ""))
    if not slug:
        problems.append("Choose a category from the list.")
    who = f.get("Who is entering?", "")
    nominated = who.startswith(NOMINATE)
    if not who:
        problems.append("Say who is entering: the developer, or someone who nominates the game.")
    if not f.get("Game name"):
        problems.append("Give the game name.")
    elif slug:
        dup = next((e for e in existing if e["category"] == slug and norm(e["game"]) == norm(f["Game name"])
                    and e["number"] != issue["number"]), None)
        if dup:
            problems.append(f"This game is already on the ballot in this category as #{dup['number']}. "
                            "Vote there, so the votes do not split. If you made the game, comment there "
                            "to confirm the AI use (see RULES.md).")
    dev = f.get("Developer's GitHub username (for a nomination, optional)", "").strip().lstrip("@")
    if dev and not re.fullmatch(r"[A-Za-z0-9-]{1,39}", dev):
        problems.append("The developer's GitHub username is not valid. Give only the username, or leave it empty.")
    m = re.fullmatch(r"\d{4}-\d{2}-\d{2}", f.get("First release date", ""))
    if not m:
        problems.append("Write the first release date as YYYY-MM-DD.")
    else:
        day = f["First release date"]
        # One day of slack: a release in Asia can be "tomorrow" in Pacific time.
        today = (now.astimezone(close_at.tzinfo) + timedelta(days=1)).strftime("%Y-%m-%d")
        if not "2026-01-01" <= day <= today:
            problems.append("The first release date must be in 2026, and not in the future. "
                            "Games first released before 2026 cannot enter.")
    if not re.match(r"https?://\S+", f.get("Download link", "")):
        problems.append("Give a download link that starts with https://.")
    ai = ai_label(f.get("AI use", ""))
    if not ai:
        problems.append("Choose how much AI was used.")
    elif ai == "ai:undisclosed" and not nominated:
        problems.append('If you made the game, say how much AI you used. "Not disclosed" is only for nominations.')
    if not f.get("How you used AI"):
        problems.append('Tell us how you used AI (write "none" if you did not).')
    if f.get("Confirm", "").count("[X]") < 3:
        problems.append("Tick all three boxes under Confirm.")

    if problems:
        out["add"] = ["needs-fix"]
        out["comment"] = ("This entry is not on the ballot yet. Edit the issue to fix this:\n\n" +
                          "\n".join(f"- {p}" for p in problems) +
                          "\n\nThe check runs again when you save.")
        return out

    out["add"] = ["entry", f"cat:{slug}", ai] + (["nominated"] if nominated else [])
    out["remove"] = ["entry-pending", "needs-fix"]
    note = ""
    if nominated:
        to = f"@{dev}: your game was nominated." if dev else "If you made this game:"
        note = (f"\n\n{to} use the **Developer request** form (New issue → Developer request) to set "
                "the AI label yourself or to withdraw the entry. After voting opens you can also comment "
                "`/ai none`, `/ai some`, `/ai most`, `/ai all`, `/ai agent` or `/withdraw` here. "
                "If you do not use GitHub, ask the organizer in a new issue."
                + (f"\n<!-- dev:{dev} -->" if dev else ""))
    out["comment"] = (f"✅ **On the ballot** in *{f['Category']}*.\n\n" + VOTE_HELP + note)
    out["lock"] = now < ts(awards["voting_opens"])  # no 👍 or comments until voting opens
    return out


def apply(repo: str, issue: dict, result: dict) -> None:
    n = issue["number"]
    have = {l["name"] for l in issue.get("labels", [])}
    if result["add"]:
        rest("POST", f"/repos/{repo}/issues/{n}/labels", {"labels": result["add"]})
    for name in result["remove"]:
        if name in have:
            rest("DELETE", f"/repos/{repo}/issues/{n}/labels/{name.replace(':', '%3A')}")
    if result["comment"]:
        body = f"{MARK}\n{result['comment']}"
        mine = [c for c in rest("GET", f"/repos/{repo}/issues/{n}/comments?per_page=100")
                if MARK in (c.get("body") or "")]
        if mine:
            kept = DEV_MARK.search(mine[-1].get("body") or "")
            if kept and not DEV_MARK.search(body):
                body += "\n" + kept.group(0)
            rest("PATCH", f"/repos/{repo}/issues/comments/{mine[-1]['id']}", {"body": body})
        else:
            rest("POST", f"/repos/{repo}/issues/{n}/comments", {"body": body})
    if result["close"]:
        rest("PATCH", f"/repos/{repo}/issues/{n}", {"state": "closed", "state_reason": "not_planned"})
    if result.get("lock"):
        rest("PUT", f"/repos/{repo}/issues/{n}/lock", {})


def main() -> None:
    event = json.load(open(os.environ["GITHUB_EVENT_PATH"]))
    issue = event["issue"]
    names = {l["name"] for l in issue.get("labels", [])}
    if not names & {"entry", "entry-pending", "needs-fix"}:
        return  # not an entry (a question or a bug report)
    repo = os.environ["GITHUB_REPOSITORY"]
    existing = [] if "entry" in names else list_entries(repo)
    result = evaluate(issue, load_awards(), now_utc(), existing)
    print(json.dumps(result, indent=2))
    apply(repo, issue, result)


if __name__ == "__main__":
    main()
