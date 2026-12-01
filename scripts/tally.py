#!/usr/bin/env python3
"""Count the votes and write the results pages in docs/.

A vote is a 👍 reaction on the first post of an entry issue. Rules (see RULES.md):
- only open issues with the `entry` label are on the ballot;
- only 👍 given while voting is open count;
- the account must be a user account made before voting opened;
- one vote per account per category: if an account gives 👍 to more than one entry
  in a category, only its newest 👍 counts.

count() has no network calls, so tests can call it directly. Anyone can run this
script with their own token and get the same result:
    GITHUB_TOKEN=... GITHUB_REPOSITORY=owner/repo python3 scripts/tally.py
"""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AI_NAMES, ROOT, graphql, load_awards, now_utc, parse_form, ts  # noqa: E402

DOCS = ROOT / "docs"
FINAL = DOCS / "FINAL"

ISSUES_Q = """
query($owner:String!, $name:String!, $after:String) {
  repository(owner:$owner, name:$name) {
    issues(labels:["entry"], states:OPEN, first:50, after:$after) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title url body createdAt author { login }
        labels(first:20) { nodes { name } }
        reactions(content:THUMBS_UP, first:100) {
          pageInfo { hasNextPage endCursor }
          nodes { createdAt user { login createdAt } }
        }
      }
    }
  }
}"""

MORE_REACTIONS_Q = """
query($owner:String!, $name:String!, $number:Int!, $after:String) {
  repository(owner:$owner, name:$name) {
    issue(number:$number) {
      reactions(content:THUMBS_UP, first:100, after:$after) {
        pageInfo { hasNextPage endCursor }
        nodes { createdAt user { login createdAt } }
      }
    }
  }
}"""


def fetch(repo: str) -> list:
    owner, name = repo.split("/")
    entries, after = [], None
    while True:
        page = graphql(ISSUES_Q, owner=owner, name=name, after=after)["repository"]["issues"]
        for n in page["nodes"]:
            reactions = list(n["reactions"]["nodes"])
            info = n["reactions"]["pageInfo"]
            while info["hasNextPage"]:
                more = graphql(MORE_REACTIONS_Q, owner=owner, name=name, number=n["number"],
                               after=info["endCursor"])["repository"]["issue"]["reactions"]
                reactions += more["nodes"]
                info = more["pageInfo"]
            labels = [l["name"] for l in n["labels"]["nodes"]]
            form = parse_form(n["body"])
            entries.append({
                "number": n["number"],
                "url": n["url"],
                "game": form.get("Game name") or n["title"].removeprefix("[Entry]").strip(),
                "credits": form.get("Credits", ""),
                "image": first_image(form.get("About the game", "")),
                "play_file": form.get("Game file for browser play (optional)", "").strip(),
                "play_ok": "[X]" in form.get("Browser play", "") and
                           form.get("Who is entering?", "").startswith("I made"),
                "download": form.get("Download link", ""),
                "status": form.get("Status", ""),
                "author": (n["author"] or {}).get("login", "ghost"),
                "category": next((l[4:] for l in labels if l.startswith("cat:")), None),
                "ai": next((l for l in labels if l.startswith("ai:")), None),
                "reactions": [
                    {"at": r["createdAt"], "login": r["user"]["login"], "joined": r["user"]["createdAt"]}
                    for r in reactions if r.get("user")  # bots and deleted accounts have no user
                ],
            })
        if not page["pageInfo"]["hasNextPage"]:
            return entries
        after = page["pageInfo"]["endCursor"]


PLAYERS = {".xex": "a8", ".atr": "a8"}   # file type -> player in docs/play/
MAX_GAME_BYTES = 4 * 1024 * 1024


def game_file_name(url: str) -> str:
    """A safe file name for a game file URL, or "" if it is not a type we can play."""
    if not re.match(r"https://", url or ""):
        return ""
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", urllib.parse.unquote(urllib.parse.urlparse(url).path.rsplit("/", 1)[-1]))
    return name if os.path.splitext(name.lower())[1] in PLAYERS and len(name) <= 80 else ""


def play_url(number: int, name: str, game: str) -> str:
    player = PLAYERS[os.path.splitext(name.lower())[1]]
    q = urllib.parse.urlencode({"game": f"../../games/{number}/{name}", "title": game, "entry": number})
    return f"play/{player}/?{q}"


def mirror(entries: list) -> None:
    """Keep a copy of each allowed game file in docs/games/<entry>/; set entry["play"]."""
    keep = set()
    for e in entries:
        name = game_file_name(e.get("play_file", ""))
        if not (e.get("play_ok") and name):
            continue
        d = DOCS / "games" / str(e["number"])
        src = d / "source.txt"
        if not ((d / name).exists() and src.exists() and src.read_text().strip() == e["play_file"]):
            try:
                req = urllib.request.Request(e["play_file"], headers={"User-Agent": "Claude"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = r.read(MAX_GAME_BYTES + 1)
                if len(data) > MAX_GAME_BYTES or not data:
                    print(f"#{e['number']}: game file empty or too big; skipped")
                    continue
            except Exception as err:  # a broken link must not stop the count
                print(f"#{e['number']}: could not fetch the game file: {err}")
                continue
            if d.exists():
                for old in d.iterdir():
                    old.unlink()
            d.mkdir(parents=True, exist_ok=True)
            (d / name).write_bytes(data)
            src.write_text(e["play_file"] + "\n")
        keep.add(str(e["number"]))
        e["play"] = play_url(e["number"], name, e["game"])
    games = DOCS / "games"
    if games.exists():  # withdrawn entries or removed permission: remove the copy
        for d in games.iterdir():
            if d.is_dir() and d.name not in keep:
                for f in d.iterdir():
                    f.unlink()
                d.rmdir()


def first_image(text: str) -> str:
    """The first https picture in an entry's text (markdown or <img>), or ""."""
    m = re.search(r"!\[[^\]]*\]\((https://[^)\s]+)\)|<img[^>]+src=[\"'](https://[^\"']+)", text or "")
    return (m.group(1) or m.group(2)) if m else ""


def count(entries: list, awards: dict) -> dict:
    opens, closes = ts(awards["voting_opens"]), ts(awards["voting_closes"])
    cutoff = ts(awards["voter_account_created_before"])
    skipped = defaultdict(int)
    newest = {}  # (category, login) -> (time, entry number)
    for e in entries:
        if not e["category"]:
            continue
        for r in e["reactions"]:
            at = ts(r["at"])
            if at < opens:
                skipped["before voting opened"] += 1
            elif at > closes:
                skipped["after voting closed"] += 1
            elif ts(r["joined"]) >= cutoff:
                skipped["account too new"] += 1
            else:
                key = (e["category"], r["login"])
                if key in newest:
                    skipped["replaced by a newer vote in the same category"] += 1
                if key not in newest or at > newest[key][0]:
                    newest[key] = (at, e["number"])
    votes = defaultdict(list)
    for (cat, login), (at, number) in newest.items():
        votes[number].append(login)

    by_cat = {c["slug"]: [] for c in awards["categories"]}
    for e in entries:
        if e["category"] in by_cat:
            by_cat[e["category"]].append({
                k: e.get(k, "") for k in ("number", "url", "game", "credits", "download", "status", "author", "ai", "image", "play")
            } | {"votes": len(votes[e["number"]]), "voters": sorted(votes[e["number"]])})
    for rows in by_cat.values():
        rows.sort(key=lambda r: (-r["votes"], r["game"].lower()))
        rank = 0
        for i, r in enumerate(rows):
            if i == 0 or r["votes"] != rows[i - 1]["votes"]:
                rank = i + 1
            r["rank"] = rank  # ties share a rank
    return {
        "categories": [{"slug": c["slug"], "name": c["name"], "entries": by_cat[c["slug"]]}
                       for c in awards["categories"]],
        "counted_votes": len(newest),
        "voters": len({login for (_, login) in newest}),
        "not_counted": dict(skipped),
    }


def phase(awards: dict, now) -> str:
    if now < ts(awards["voting_opens"]):
        return "Entries are open. Voting opens when entries close; until then, entries are locked."
    if now > ts(awards["voting_closes"]):
        return "Voting is closed. These are the final results."
    return "Entries are closed. Voting is open."


def md_cell(s: str) -> str:
    return s.replace("\\", "\\\\").replace("|", "\\|").replace("[", "\\[").replace("]", "\\]").replace("\n", " ")


def write_pages(result: dict, awards: dict, now, repo: str) -> None:
    DOCS.mkdir(exist_ok=True)
    stamp = now.strftime("%Y-%m-%d %H:%M UTC")
    status = phase(awards, now)
    repo_url = f"https://github.com/{repo}"
    enter_url = f"{repo_url}/issues/new?template=entry.yml"
    notify_url = f"{repo_url}/issues?q=is%3Aissue+label%3Aannouncement"
    voting = ts(awards["voting_opens"]) <= now <= ts(awards["voting_closes"])
    show_votes = now >= ts(awards["voting_opens"])  # no counts or ranks before voting opens
    entries_closed = now > ts(awards["submissions_close"])
    (DOCS / "results.json").write_text(json.dumps(result | {"updated": stamp, "status": status}, indent=2,
                                                  ensure_ascii=False))

    # Markdown copy of the page (also served as index.md for agents and text readers).
    md = [f"# {awards['name']}", "",
          f"{status} Updated {stamp}." + (f" Counted votes: {result['counted_votes']} from {result['voters']} accounts."
                                          if show_votes else ""), "",
          f"Enter a game: {enter_url}  ", f"Rules: {repo_url}/blob/main/RULES.md  ",
          f"Never made a game? Paste this prompt into an AI chat and it interviews you: {repo_url}/blob/main/prompts/first-game.md  ",
          "Voting opens when entries close (December 15, 2026, 00:00 PT) and closes December 23, 2026, 23:59:59 PT. "
          "Then vote by clicking 👍 on the first post of an entry issue. One vote per GitHub account per category. "
          f"Get an email when voting opens: subscribe to {notify_url}", ""]
    for c in result["categories"]:
        md += [f"## {c['name']}", ""]
        if not c["entries"]:
            md += ["No entries yet.", ""]
            continue
        site = f"https://{repo.split('/')[0]}.github.io/{repo.split('/')[1]}/"
        if show_votes:
            md += ["| Rank | Game | Votes | AI use | Play | Entry |", "|---|---|---|---|---|---|"]
        else:
            md += ["| Game | AI use | Play | Entry |", "|---|---|---|---|"]
        for e in c["entries"]:
            play = f"[play in browser]({site}{e['play']})" if e.get("play") else ""
            cells = [md_cell(e["game"]), AI_NAMES.get(e["ai"], "?"), play, f"[#{e['number']}]({e['url']})"]
            if show_votes:
                cells = [str(e["rank"]), cells[0], str(e["votes"])] + cells[1:]
            md.append("| " + " | ".join(cells) + " |")
        md.append("")
    if result["not_counted"]:
        md += ["## Reactions not counted", ""] + [f"- {k}: {v}" for k, v in sorted(result["not_counted"].items())] + [""]
    (DOCS / "index.md").write_text("\n".join(md))
    (DOCS / "llms.txt").write_text(
        f"# {awards['name']}\n\n> Awards for new Atari homebrew games of 2026, made with AI or without. "
        "People vote with their GitHub accounts: one vote per account per category.\n\n"
        f"- [Results (markdown)](index.md): live standings\n- [Results (JSON)](results.json)\n"
        f"- [Rules]({repo_url}/blob/main/RULES.md)\n- [Enter a game]({enter_url})\n")

    e = html.escape
    sf = awards.get("signup_form") or {}
    signup = ""
    if sf.get("action") and now < ts(awards["voting_opens"]):
        # posts to a Google Form; the script sends it in the background and thanks people on this page
        signup = (f'<form class=signup id=signup action="{e(sf["action"])}" method="post" target="_blank">'
                  '<label for=su-email>📬 Get an email when voting opens (Dec 15):</label>'
                  f'<span><input type=email name="{e(sf["field"])}" id=su-email placeholder="you@example.com" required>'
                  '<button type=submit>Notify me</button></span>'
                  '<small>One email when voting opens, one on the last day. Nothing else.</small>'
                  '<p class=done hidden>✅ Done. We will email you when voting opens.</p></form>')
    starter = ""
    prompt_file = ROOT / "prompts" / "first-game.md"
    if not entries_closed and prompt_file.exists():
        starter = ("<section class=starter><h2>🕹️ Never made a game? Let an AI interview you.</h2>"
                   "<p>Copy this prompt into Claude, ChatGPT or any AI chat. It asks what you like, suggests three "
                   "small game ideas you can finish by December 14, then helps you build one and enter it.</p>"
                   "<p class=actions><button class='btn primary' type=button id=copy-prompt>Copy prompt</button>"
                   f"<a class=btn href='{e(repo_url)}/blob/main/prompts/first-game.md'>Read it on GitHub</a></p>"
                   "<details><summary>Show the prompt</summary>"
                   f"<pre id=prompt>{e(prompt_file.read_text().strip())}</pre></details></section>")
    sections, empty = [], []
    for c in result["categories"]:
        if not c["entries"]:
            empty.append(c["name"])
            continue
        cards = []
        for x in c["entries"]:
            target = x.get("play") or x["url"]
            shot = (f"<a class=shotlink href='{e(target)}'><img class=shot loading=lazy alt='' src='{e(x['image'])}'></a>"
                    if x.get("image") else "")
            buttons = []
            if x.get("play"):
                buttons.append(f"<a class='btn primary' href='{e(x['play'])}'>▶ Play in your browser</a>")
            if re.match(r"https?://", x.get("download") or ""):
                buttons.append(f"<a class=btn href='{e(x['download'])}'>Download</a>")
            buttons.append(f"<a class=btn href='{e(x['url'])}'>{'👍 Vote' if voting else 'Entry page'}</a>")
            votes = (f"<span class=votes><b>{x['votes']}</b> vote{'' if x['votes'] == 1 else 's'}</span>"
                     if show_votes else "")
            rank = f"<span class='rank r{min(x['rank'], 4)}'>#{x['rank']}</span>" if show_votes else ""
            cards.append(f"<article class=game>{shot}<div class=info>{rank}<h3>{e(x['game'])}</h3>"
                         f"<p class=credits>{e(x['credits'])}</p>"
                         f"<p class=meta><span class='ai {e(x['ai'] or '')}'>{e(AI_NAMES.get(x['ai'], '?'))}</span>{votes}</p>"
                         f"<p class=actions>{''.join(buttons)}</p></div></article>")
        body = "".join(cards)
        sections.append(f"<section><h2>{e(c['name'])}</h2>{body}</section>")
    if not sections:
        sections.append("<section><h2>No entries yet</h2><p class=empty>Be the first: "
                        f"<a href='{e(enter_url)}'>enter a game</a>.</p></section>")

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(awards['name'])}</title>
<link rel="alternate" type="text/markdown" href="index.md">
<link rel="icon" href="logo.svg" type="image/svg+xml">
<style>
:root{{--bg:#14110f;--fg:#f3ead8;--dim:#a89f8f;--acc:#e8702a;--line:#3a332c}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 ui-monospace,Menlo,monospace}}
header{{padding:40px 20px 24px;max-width:920px;margin:auto}}.logo{{display:block;margin-bottom:12px;image-rendering:pixelated}}
h1{{margin:0;line-height:1.1;font-size:clamp(28px,6vw,48px);letter-spacing:.02em;
  background:linear-gradient(#ffd23f 0 25%,#f78c1f 25% 50%,#e8432a 50% 75%,#b0237f 75%);-webkit-background-clip:text;color:transparent}}
.status{{color:var(--dim)}}nav a{{display:inline-block;margin:12px 12px 0 0;padding:8px 14px;border:2px solid var(--acc);
  color:var(--fg);text-decoration:none}}nav a:first-child{{background:var(--acc);color:#000}}
main{{max-width:920px;margin:auto;padding:0 20px 60px}}section{{border-top:1px solid var(--line);padding:8px 0 16px}}
h2{{font-size:17px;color:var(--acc)}}table{{width:100%;border-collapse:collapse;table-layout:fixed}}th:nth-child(1){{width:2.5em}}th:nth-child(3){{width:5em}}th:nth-child(4){{width:9em}}th:nth-child(5){{width:6em}}td{{overflow-wrap:anywhere}}
th{{text-align:left;color:var(--dim);font-weight:normal;font-size:13px}}td,th{{padding:6px 8px;vertical-align:top}}
tr+tr td{{border-top:1px solid var(--line)}}td a{{color:var(--fg)}}td small{{display:block;color:var(--dim);font-size:12px}}
.n{{font-size:20px;font-weight:bold}}.r1 .n{{color:#ffd23f}}.ai{{font-size:12px;padding:2px 6px;border:1px solid var(--line);white-space:nowrap}}
.ai\\:all,.ai\\:most,.ai\\:agent{{border-color:#b0237f}}.vote{{white-space:nowrap;text-decoration:none}}.empty{{color:var(--dim)}}.empty a{{color:var(--acc)}}
.game{{display:grid;grid-template-columns:minmax(0,320px) 1fr;gap:18px;padding:14px 0;border-top:1px solid var(--line)}}
.game:first-of-type{{border-top:0}}@media (max-width:640px){{.game{{grid-template-columns:1fr}}}}
.shot{{display:block;width:100%;border:1px solid var(--line);image-rendering:pixelated}}
.game h3{{margin:0 0 4px;font-size:20px}}.credits{{margin:0 0 10px;color:var(--dim);font-size:13px}}
.meta{{margin:0 0 12px;display:flex;gap:14px;align-items:center}}.votes b{{font-size:20px;color:#ffd23f}}
.rank{{display:inline-block;margin-bottom:4px;color:var(--dim)}}.rank.r1{{color:#ffd23f;font-weight:bold}}
.actions{{display:flex;flex-wrap:wrap;gap:8px;margin:0}}
.starter{{border:2px solid var(--line);padding:4px 16px 16px;margin:8px 0 8px}}.starter p{{max-width:640px}}
.starter details{{margin-top:12px}}.starter summary{{cursor:pointer;color:var(--dim)}}
.starter pre{{white-space:pre-wrap;background:#000;border:1px solid var(--line);padding:12px;font-size:13px;max-height:360px;overflow:auto}}
button.btn{{font:inherit;cursor:pointer}}
.signup .done{{margin:4px 0 0;color:#7ee2a0}}
.btn{{display:inline-block;padding:8px 14px;border:2px solid var(--acc);color:var(--fg);text-decoration:none;white-space:nowrap}}
.btn.primary{{background:var(--acc);color:#000;font-weight:bold}}.btn:hover{{background:#3a2010}}.btn.primary:hover{{background:#ff8a3d}}
.signup{{margin:18px 0 4px;padding:14px;border:2px solid var(--acc);max-width:560px}}
.signup label{{display:block;margin-bottom:8px}}.signup span{{display:flex;gap:8px}}
.signup input{{flex:1;padding:8px;font:inherit;background:#000;color:var(--fg);border:1px solid var(--line)}}
.signup button{{padding:8px 14px;font:inherit;background:var(--acc);color:#000;border:0;cursor:pointer}}
.signup small{{display:block;margin-top:8px;color:var(--dim);font-size:12px}}
footer{{color:var(--dim);font-size:13px;max-width:920px;margin:auto;padding:0 20px 40px}}
</style></head><body>
<header><img class=logo src="logo.svg" alt="" width="84" height="88"><h1>{e(awards['name'])}</h1>
<p>New Atari homebrew games of 2026. Made with AI, or without.<br>
2600, 7800, 8-bit/5200, Lynx, Jaguar, ST. One vote per GitHub account per category.</p>
<p class=status>{e(status)}<br>
<b>Entries:</b> {'closed' if entries_closed else 'now to Dec 14'} · <b>Voting:</b> Dec 15 to Dec 23 (Pacific time)<br>
Updated {e(stamp)}{(' · ' + str(result['counted_votes']) + ' votes from ' + str(result['voters']) + ' accounts') if show_votes else ''}</p>
{signup}
<nav>{'' if entries_closed else f'<a href="{e(enter_url)}">Enter a game</a>'}<a href="{e(repo_url)}/blob/main/RULES.md">Rules</a>
<a href="{e(repo_url)}/issues?q=is%3Aissue+is%3Aopen+label%3Aentry">All entries</a></nav></header>
<main>{starter}{''.join(sections)}</main>
<script>
const su = document.getElementById("signup");
if (su) su.addEventListener("submit", async (ev) => {{
  ev.preventDefault();
  const btn = su.querySelector("button");
  btn.disabled = true;
  try {{
    await fetch(su.action, {{ method: "POST", mode: "no-cors", body: new FormData(su) }});
    su.querySelector("span").hidden = true;
    su.querySelector(".done").hidden = false;
  }} catch (err) {{ su.submit(); }}
}});
const b = document.getElementById("copy-prompt");
if (b) b.addEventListener("click", async () => {{
  try {{ await navigator.clipboard.writeText(document.getElementById("prompt").textContent); b.textContent = "Copied ✓"; }}
  catch (err) {{ document.querySelector(".starter details").open = true; b.textContent = "Select the text below"; }}
  setTimeout(() => {{ b.textContent = "Copy prompt"; }}, 2500);
}});
</script>
<footer>From Dec 15 to Dec 23, vote by opening an entry and clicking 👍 on its first post. Before that, entries
are locked: play them now. Your newest 👍 in a category is your vote.
The count is public and anyone can run it again: <code>scripts/tally.py</code>.
Not part of, and not endorsed by, Atari, AtariAge or ZeroPage Homebrew.</footer>
</body></html>
"""
    (DOCS / "index.html").write_text(page)


def main() -> None:
    awards = load_awards()
    now = now_utc()
    if FINAL.exists():
        print("Final results are already written; nothing to do.")
        return
    repo = os.environ["GITHUB_REPOSITORY"]
    entries = fetch(repo)
    mirror(entries)
    result = count(entries, awards)
    write_pages(result, awards, now, repo)
    if now > ts(awards["voting_closes"]):
        FINAL.write_text(f"Final count made {now.isoformat()}\n")
    print(json.dumps({k: result[k] for k in ("counted_votes", "voters", "not_counted")}, indent=2))


if __name__ == "__main__":
    main()
