"""Run: python3 -m unittest discover -s tests"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_entry  # noqa: E402
import commands  # noqa: E402
import tally  # noqa: E402
from common import load_awards, parse_form, ts  # noqa: E402

AW = load_awards()


def body(**over):
    f = {
        "Category": "Atari 2600 Game (Original)",
        "Who is entering?": "I made this game (or I am on its team)",
        "Developer's GitHub username (for a nomination, optional)": "_No response_",
        "Game name": "Robo Duck",
        "Credits": "Code: Ann + Claude",
        "Status": "Completed",
        "First release date": "2026-11-20",
        "Download link": "https://example.com/robo.bin",
        "Source code link (optional)": "_No response_",
        "Tested on": "Stella 7",
        "AI use": "Most code by AI",
        "How you used AI": "Claude wrote the kernel.",
        "About the game": "A duck.",
        "Confirm": "- [X] a\n- [X] b\n- [X] c",
    }
    f.update(over)
    return "\n\n".join(f"### {k}\n\n{v}" for k, v in f.items())


def issue(created="2026-11-28T10:00:00Z", labels=("entry-pending",), **over):
    return {"number": 1, "created_at": created, "labels": [{"name": l} for l in labels], "body": body(**over)}


NOW = ts("2026-11-28T12:00:00Z")


class CheckEntry(unittest.TestCase):
    def test_form_parse(self):
        f = parse_form(body())
        self.assertEqual(f["Game name"], "Robo Duck")
        self.assertEqual(f["Source code link (optional)"], "")

    def test_good_entry_goes_on_ballot(self):
        r = check_entry.evaluate(issue(), AW, NOW)
        self.assertEqual(r["add"], ["entry", "cat:2600-original", "ai:most"])
        self.assertIn("entry-pending", r["remove"])
        self.assertFalse(r["close"])

    def test_problems_listed(self):
        r = check_entry.evaluate(issue(**{"First release date": "2025-12-31", "Download link": "nope",
                                          "Confirm": "- [X] a\n- [ ] b\n- [X] c"}), AW, NOW)
        self.assertEqual(r["add"], ["needs-fix"])
        for word in ("2026", "https", "boxes"):
            self.assertIn(word, r["comment"])

    def test_future_release_date_rejected(self):
        r = check_entry.evaluate(issue(**{"First release date": "2026-12-05"}), AW, NOW)
        self.assertEqual(r["add"], ["needs-fix"])

    def test_late_entry_closed(self):
        r = check_entry.evaluate(issue(created="2026-12-15T08:00:00Z"), AW, ts("2026-12-15T08:01:00Z"))
        self.assertTrue(r["close"])
        self.assertIn("late", r["add"])

    def test_entry_just_before_close_ok(self):
        # 23:59 PT on Dec 14 is 07:59 UTC on Dec 15.
        r = check_entry.evaluate(issue(created="2026-12-15T07:59:00Z"), AW, ts("2026-12-15T07:59:30Z"))
        self.assertIn("entry", r["add"])

    def test_category_locked_after_accept(self):
        i = issue(labels=("entry", "cat:2600-original", "ai:most"), Category="Atari 2600 Game (Port)")
        r = check_entry.evaluate(i, AW, NOW)
        self.assertNotIn("cat:2600-port", r["add"])
        self.assertIn("cannot change", r["comment"])

    def test_ai_label_can_be_corrected(self):
        i = issue(labels=("entry", "cat:2600-original", "ai:most"), **{"AI use": "All code by AI"})
        r = check_entry.evaluate(i, AW, NOW)
        self.assertEqual(r["add"], ["ai:all"])
        self.assertEqual(r["remove"], ["ai:most"])

    def test_developer_cannot_hide_ai(self):
        r = check_entry.evaluate(issue(**{"AI use": "Not disclosed (only for a nomination, when the developer has not said)"}), AW, NOW)
        self.assertEqual(r["add"], ["needs-fix"])

    def nomination(self, **over):
        f = {"Who is entering?": "I am nominating a game someone else made",
             "Developer's GitHub username (for a nomination, optional)": "@some-dev",
             "AI use": "Not disclosed (only for a nomination, when the developer has not said)",
             "How you used AI": "unknown"}
        f.update(over)
        return issue(**f)

    def test_nomination_accepted_and_developer_told(self):
        r = check_entry.evaluate(self.nomination(), AW, NOW)
        self.assertEqual(r["add"], ["entry", "cat:2600-original", "ai:undisclosed", "nominated"])
        self.assertIn("@some-dev:", r["comment"])
        self.assertIn("<!-- dev:some-dev -->", r["comment"])

    def test_nomination_bad_username(self):
        r = check_entry.evaluate(self.nomination(**{"Developer's GitHub username (for a nomination, optional)": "a b/c"}), AW, NOW)
        self.assertEqual(r["add"], ["needs-fix"])

    def test_duplicate_in_same_category(self):
        existing = [{"number": 7, "game": "ROBO-duck!", "category": "2600-original"}]
        r = check_entry.evaluate(issue(), AW, NOW, existing)
        self.assertIn("#7", r["comment"])
        other_cat = [{"number": 7, "game": "Robo Duck", "category": "2600-graphics-original"}]
        self.assertIn("entry", check_entry.evaluate(issue(), AW, NOW, other_cat)["add"])

    def test_confirmed_ai_not_overwritten_by_edit(self):
        i = issue(labels=("entry", "cat:2600-original", "ai:none", "ai-confirmed"))
        self.assertEqual(check_entry.evaluate(i, AW, NOW)["add"], [])


OLD = "2020-01-01T00:00:00Z"


def entry(n, cat, *reactions):
    return {"number": n, "url": f"https://x/{n}", "game": f"Game {n}", "credits": "", "download": "",
            "status": "", "author": "a", "category": cat, "ai": "ai:none",
            "reactions": [{"login": l, "at": at, "joined": j} for l, at, j in reactions]}


class Tally(unittest.TestCase):
    def run_count(self, entries):
        r = tally.count(entries, AW)
        rows = {e["number"]: e for c in r["categories"] for e in c["entries"]}
        return r, rows

    def test_newest_vote_in_category_wins(self):
        r, rows = self.run_count([
            entry(1, "2600-original", ("ann", "2026-12-16T00:00:00Z", OLD)),
            entry(2, "2600-original", ("ann", "2026-12-17T00:00:00Z", OLD), ("bob", "2026-12-16T00:00:00Z", OLD)),
        ])
        self.assertEqual(rows[1]["votes"], 0)
        self.assertEqual(rows[2]["votes"], 2)
        self.assertEqual(r["voters"], 2)
        self.assertEqual(r["not_counted"]["replaced by a newer vote in the same category"], 1)

    def test_one_vote_per_category_not_overall(self):
        _, rows = self.run_count([
            entry(1, "2600-original", ("ann", "2026-12-16T00:00:00Z", OLD)),
            entry(2, "7800-original", ("ann", "2026-12-16T00:00:00Z", OLD)),
        ])
        self.assertEqual((rows[1]["votes"], rows[2]["votes"]), (1, 1))

    def test_window_and_account_age(self):
        r, rows = self.run_count([entry(
            1, "lynx-all",
            ("early", "2026-12-15T07:59:59Z", OLD),          # 23:59:59 PT Dec 14: too early
            ("ok", "2026-12-15T08:00:00Z", OLD),             # 00:00 PT Dec 15: counts
            ("new", "2026-12-16T00:00:00Z", "2026-11-28T09:00:00Z"),
            ("ok2", "2026-12-24T07:59:59Z", OLD),            # 23:59:59 PT Dec 23: counts
            ("late", "2026-12-24T08:00:00Z", OLD),
        )])
        self.assertEqual(rows[1]["voters"], ["ok", "ok2"])
        self.assertEqual(r["not_counted"], {"before voting opened": 1, "account too new": 1, "after voting closed": 1})

    def test_ties_share_rank(self):
        _, rows = self.run_count([
            entry(1, "jaguar-all", ("a", "2026-12-16T00:00:00Z", OLD)),
            entry(2, "jaguar-all", ("b", "2026-12-16T00:00:00Z", OLD)),
            entry(3, "jaguar-all"),
        ])
        self.assertEqual([rows[1]["rank"], rows[2]["rank"], rows[3]["rank"]], [1, 1, 3])

    def test_pages_escape_titles(self):
        r = tally.count([entry(1, "st-all")], AW)
        r["categories"][-4]["entries"][0]["game"] = "<script>x</script> | [y]"
        with tempfile.TemporaryDirectory() as d:
            old = tally.DOCS
            tally.DOCS = Path(d)
            try:
                tally.write_pages(r, AW, NOW, "o/r")
                html = (Path(d) / "index.html").read_text()
                md = (Path(d) / "index.md").read_text()
                json.loads((Path(d) / "results.json").read_text())
            finally:
                tally.DOCS = old
        self.assertNotIn("<script>x", html)
        self.assertIn("\\|", md)

    def test_vote_buttons_only_while_voting(self):
        r = tally.count([entry(1, "st-all")], AW)
        with tempfile.TemporaryDirectory() as d:
            old = tally.DOCS
            tally.DOCS = Path(d)
            try:
                tally.write_pages(r, AW, ts("2026-12-01T00:00:00Z"), "o/r")
                before = (Path(d) / "index.html").read_text()
                tally.write_pages(r, AW, ts("2026-12-16T00:00:00Z"), "o/r")
                during = (Path(d) / "index.html").read_text()
            finally:
                tally.DOCS = old
        self.assertIn("Entry page", before)
        self.assertNotIn("class=votes", before)   # no vote counts before voting opens
        self.assertNotIn("class='rank", before)
        self.assertIn("embed-subscribe/aiatariawards", before)   # email form until voting opens
        self.assertNotIn("👍 Vote", before)
        self.assertIn("👍 Vote", during)
        self.assertIn("class=votes", during)
        self.assertNotIn("Enter a game", during)   # entries are closed by then
        self.assertIn("Let an AI interview you", before)
        self.assertNotIn("Let an AI interview you", during)
        self.assertNotIn("Notify me", during)


class Images(unittest.TestCase):
    def test_first_image(self):
        self.assertEqual(tally.first_image("hi ![a](https://x/a.png) ![b](https://x/b.png)"), "https://x/a.png")
        self.assertEqual(tally.first_image('<img width=3 src="https://x/c.gif">'), "https://x/c.gif")
        self.assertEqual(tally.first_image("![a](http://x/a.png) no https"), "")


class BrowserPlay(unittest.TestCase):
    def test_game_file_name(self):
        self.assertEqual(tally.game_file_name("https://github.com/a/b/releases/download/v1/trim%20tree.xex"), "trim_tree.xex")
        self.assertEqual(tally.game_file_name("http://x/game.xex"), "")      # https only
        self.assertEqual(tally.game_file_name("https://x/game.exe"), "")     # not a game type
        self.assertEqual(tally.game_file_name("https://x/releases/tag/v1"), "")

    def test_play_url(self):
        u = tally.play_url(3, "g.xex", "Trim & Tree")
        self.assertTrue(u.startswith("play/a8/?game=..%2F..%2Fgames%2F3%2Fg.xex"))
        self.assertIn("title=Trim+%26+Tree", u)


class Announce(unittest.TestCase):
    def test_notes_timing(self):
        import announce
        ns = announce.notes(AW, "s", "e")
        self.assertEqual(ns[0][1], ts("2026-12-15T08:00:00Z"))
        self.assertEqual(ns[1][1], ts("2026-12-23T07:59:59Z"))


class Locks(unittest.TestCase):
    def test_lock_plan(self):
        import announce
        entries = [(1, False), (2, True)]
        self.assertEqual(announce.lock_plan(entries, AW, ts("2026-12-01T00:00:00Z")), [(1, "lock")])
        self.assertEqual(announce.lock_plan(entries, AW, ts("2026-12-15T08:00:00Z")), [(2, "unlock")])
        self.assertEqual(announce.lock_plan(entries, AW, ts("2026-12-24T08:00:00Z")), [(1, "lock")])

    def test_accepted_entry_locked_before_voting(self):
        self.assertTrue(check_entry.evaluate(issue(), AW, NOW)["lock"])


class Commands(unittest.TestCase):
    ISSUE = {"user": {"login": "nominator"}, "labels": [{"name": "entry"}, {"name": "ai:undisclosed"}]}
    BOT = "<!-- open-homebrew-awards:check -->\nOn the ballot\n<!-- dev:Real-Dev -->"

    def c(self, login, body, assoc="NONE"):
        return {"user": {"login": login}, "body": body, "author_association": assoc}

    def test_named_developer_sets_ai(self):
        r = commands.decide(self.ISSUE, self.c("real-dev", "/ai most"), self.BOT)
        self.assertEqual(r["add"], ["ai:most", "ai-confirmed"])
        self.assertEqual(r["remove"], ["ai:undisclosed"])

    def test_stranger_refused(self):
        r = commands.decide(self.ISSUE, self.c("someone", "/withdraw"), self.BOT)
        self.assertFalse(r["close"])
        self.assertIn("only the developer", r["reply"])

    def test_owner_and_author_can_withdraw(self):
        self.assertTrue(commands.decide(self.ISSUE, self.c("tito", "/withdraw", "OWNER"), self.BOT)["close"])
        self.assertTrue(commands.decide(self.ISSUE, self.c("nominator", "/withdraw"), self.BOT)["close"])

    def test_request_form(self):
        f = {"Entry number": "#12", "Request": "AI use: Most code by AI"}
        self.assertEqual(commands.request_to_command(f), (12, "/ai most"))
        f = {"Entry number": "12", "Request": "New download link",
             'New download link (only for "New download link")': "https://x/y.xex"}
        self.assertEqual(commands.request_to_command(f), (12, "/link https://x/y.xex"))
        r = commands.decide(self.ISSUE, self.c("nominator", "/link https://x/y.xex"), self.BOT)
        self.assertEqual(r["link"], "https://x/y.xex")
        self.assertIsNone(commands.request_to_command({"Entry number": "", "Request": "Withdraw the entry"})[0])

    def test_agent_label(self):
        r = commands.decide(self.ISSUE, self.c("real-dev", "/ai agent"), self.BOT)
        self.assertEqual(r["add"], ["ai:agent", "ai-confirmed"])
        self.assertEqual(check_entry.evaluate(issue(**{"AI use": "Agent built (an AI agent made this game and is entering it)"}),
                                              AW, NOW)["add"][2], "ai:agent")

    def test_bad_level_and_plain_comment(self):
        self.assertIn("Use `/ai", commands.decide(self.ISSUE, self.c("real-dev", "/ai lots"), self.BOT)["reply"])
        self.assertIsNone(commands.decide(self.ISSUE, self.c("real-dev", "great game!"), self.BOT)["reply"])


if __name__ == "__main__":
    unittest.main()
