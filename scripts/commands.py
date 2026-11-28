#!/usr/bin/env python3
"""Handle developer commands in comments on an entry.

  /ai none | assisted | mostly | fully   set the AI label (and lock it against edits)
  /withdraw                              take the entry off the ballot

Who can use them: the developer named in a nomination (the GitHub username the
bot recorded when it accepted the entry), the person who opened the entry, and
the repo's owner or collaborators. Runs from .github/workflows/commands.yml.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_entry import DEV_MARK, MARK  # noqa: E402
from common import AI_NAMES, rest  # noqa: E402

CMD = re.compile(r"^\s*/(ai|withdraw)\b[ \t]*(\S*)", re.I | re.M)
LEVELS = {"none": "ai:none", "assisted": "ai:assisted", "mostly": "ai:mostly", "fully": "ai:fully"}
STAFF = {"OWNER", "MEMBER", "COLLABORATOR"}


def decide(issue: dict, comment: dict, bot_body: str) -> dict:
    """Return {'add', 'remove', 'reply', 'close'} with no network calls."""
    out = {"add": [], "remove": [], "reply": None, "close": False}
    m = CMD.search(comment.get("body") or "")
    labels = {l["name"] for l in issue.get("labels", [])}
    if not m or "entry" not in labels:
        return out
    who = comment["user"]["login"].lower()
    dev = DEV_MARK.search(bot_body or "")
    allowed = (comment.get("author_association") in STAFF
               or who == issue["user"]["login"].lower()
               or (dev and who == dev.group(1).lower()))
    if not allowed:
        out["reply"] = (f"@{comment['user']['login']}: only the developer named in this entry, the person who "
                        "opened it, or the organizer can do that. If you made this game, open a new issue "
                        "and ask the organizer.")
        return out
    if m.group(1).lower() == "withdraw":
        out.update(add=["withdrawn"], close=True,
                   reply="This entry is withdrawn and is no longer on the ballot. Its votes do not count.")
        return out
    level = LEVELS.get(m.group(2).lower())
    if not level:
        out["reply"] = "Use `/ai none`, `/ai assisted`, `/ai mostly` or `/ai fully`."
        return out
    out["add"] = [level, "ai-confirmed"]
    out["remove"] = [l for l in labels if l.startswith("ai:") and l != level]
    out["reply"] = f"AI use is now **{AI_NAMES[level]}**, confirmed by @{comment['user']['login']}."
    return out


def main() -> None:
    event = json.load(open(os.environ["GITHUB_EVENT_PATH"]))
    issue, comment = event["issue"], event["comment"]
    if MARK in (comment.get("body") or "") or comment["user"].get("type") == "Bot":
        return
    repo = os.environ["GITHUB_REPOSITORY"]
    n = issue["number"]
    bot = [c for c in rest("GET", f"/repos/{repo}/issues/{n}/comments?per_page=100")
           if MARK in (c.get("body") or "")]
    out = decide(issue, comment, bot[-1]["body"] if bot else "")
    print(json.dumps(out, indent=2))
    if out["add"]:
        rest("POST", f"/repos/{repo}/issues/{n}/labels", {"labels": out["add"]})
    for name in out["remove"]:
        rest("DELETE", f"/repos/{repo}/issues/{n}/labels/{name.replace(':', '%3A')}")
    if out["reply"]:
        rest("POST", f"/repos/{repo}/issues/{n}/comments", {"body": out["reply"]})
    if out["close"]:
        rest("PATCH", f"/repos/{repo}/issues/{n}", {"state": "closed", "state_reason": "not_planned"})


if __name__ == "__main__":
    main()
