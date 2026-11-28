#!/usr/bin/env python3
"""Handle developer commands for an entry.

Two ways in:
- a comment on the entry (works while the entry is unlocked, during voting):
    /ai none | some | most | all | agent   set the AI label (and lock it against edits)
    /withdraw                              take the entry off the ballot
- a "Developer request" issue (works any time, also while entries are locked before voting):
    the same, plus a new download link.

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
from common import AI_NAMES, parse_form, rest  # noqa: E402

CMD = re.compile(r"^\s*/(ai|withdraw|link)\b[ \t]*(\S*)", re.I | re.M)
LEVELS = {"none": "ai:none", "some": "ai:some", "most": "ai:most", "all": "ai:all", "agent": "ai:agent"}
STAFF = {"OWNER", "MEMBER", "COLLABORATOR"}


def decide(issue: dict, comment: dict, bot_body: str) -> dict:
    """Return {'add', 'remove', 'reply', 'close'} with no network calls."""
    out = {"add": [], "remove": [], "reply": None, "close": False, "link": None}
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
    if m.group(1).lower() == "link":
        url = m.group(2)
        if not re.match(r"https?://\S+$", url):
            out["reply"] = "The new download link must start with https://."
            return out
        out["link"] = url
        out["reply"] = f"The download link is now {url}"
        return out
    if m.group(1).lower() == "withdraw":
        out.update(add=["withdrawn"], close=True,
                   reply="This entry is withdrawn and is no longer on the ballot. Its votes do not count.")
        return out
    level = LEVELS.get(m.group(2).lower())
    if not level:
        out["reply"] = "Use `/ai none`, `/ai some`, `/ai most`, `/ai all` or `/ai agent`."
        return out
    out["add"] = [level, "ai-confirmed"]
    out["remove"] = [l for l in labels if l.startswith("ai:") and l != level]
    out["reply"] = f"AI use is now **{AI_NAMES[level]}**, confirmed by @{comment['user']['login']}."
    return out


def request_to_command(form: dict):
    """A Developer request form -> (entry number, command text), or (None, error)."""
    m = re.search(r"\d+", form.get("Entry number", ""))
    if not m:
        return None, "Give the entry number (for example 12)."
    req = form.get("Request", "")
    if req.startswith("AI use: "):
        level = {"No code by AI": "none", "Some code by AI": "some", "Most code by AI": "most",
                 "All code by AI": "all", "Agent built": "agent"}.get(req[8:])
        return int(m.group()), f"/ai {level}"
    if req == "New download link":
        return int(m.group()), "/link " + form.get('New download link (only for "New download link")', "").strip()
    if req == "Withdraw the entry":
        return int(m.group()), "/withdraw"
    return None, "Choose a request."


def act(repo: str, issue: dict, out: dict) -> None:
    n = issue["number"]
    if out["add"]:
        rest("POST", f"/repos/{repo}/issues/{n}/labels", {"labels": out["add"]})
    for name in out["remove"]:
        rest("DELETE", f"/repos/{repo}/issues/{n}/labels/{name.replace(':', '%3A')}")
    if out.get("link"):
        body = issue.get("body") or ""
        body = re.sub(r"(### Download link\s*\n\s*\n)(.*?)(\n\s*\n###|\Z)",
                      lambda mm: mm.group(1) + out["link"] + mm.group(3), body, count=1, flags=re.S)
        rest("PATCH", f"/repos/{repo}/issues/{n}", {"body": body})
    if out["reply"]:
        rest("POST", f"/repos/{repo}/issues/{n}/comments", {"body": out["reply"]})
    if out["close"]:
        rest("PATCH", f"/repos/{repo}/issues/{n}", {"state": "closed", "state_reason": "not_planned"})


def bot_body(repo: str, n: int) -> str:
    bot = [c for c in rest("GET", f"/repos/{repo}/issues/{n}/comments?per_page=100")
           if MARK in (c.get("body") or "")]
    return bot[-1]["body"] if bot else ""


def main() -> None:
    event = json.load(open(os.environ["GITHUB_EVENT_PATH"]))
    repo = os.environ["GITHUB_REPOSITORY"]
    if "comment" in event:  # a comment on an entry
        issue, comment = event["issue"], event["comment"]
        if MARK in (comment.get("body") or "") or comment["user"].get("type") == "Bot":
            return
        out = decide(issue, comment, bot_body(repo, issue["number"]))
        print(json.dumps(out, indent=2))
        act(repo, issue, out)
        return
    req = event["issue"]  # a Developer request issue
    if "dev-request" not in {l["name"] for l in req.get("labels", [])}:
        return
    number, cmd = request_to_command(parse_form(req.get("body") or ""))
    rn = req["number"]
    if number is None:
        rest("POST", f"/repos/{repo}/issues/{rn}/comments", {"body": cmd + " Edit this request to fix it."})
        return
    target = rest("GET", f"/repos/{repo}/issues/{number}")
    fake = {"user": req["user"], "body": cmd, "author_association": req.get("author_association")}
    out = decide(target, fake, bot_body(repo, number))
    print(json.dumps(out, indent=2))
    if not out["reply"]:
        out["reply"] = f"#{number} is not an entry on the ballot."
    elif out["add"] or out["close"] or out.get("link"):
        act(repo, target, out)
        out["reply"] = f"Done on #{number}: " + out["reply"]
    rest("POST", f"/repos/{repo}/issues/{rn}/comments", {"body": out["reply"]})
    rest("PATCH", f"/repos/{repo}/issues/{rn}", {"state": "closed"})


if __name__ == "__main__":
    main()
