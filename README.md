<img src="docs/logo.svg" alt="" width="96">

# AI Awards for Atari 2026

*New Atari homebrew games of 2026. Made with AI, or without.*

Awards for new games for Atari systems made in 2026: **2600, 7800, 8-bit/5200, Lynx, Jaguar and ST**.
**Games made with AI are welcome.** Every entry says how much AI it used, and the voters decide.
People vote with their GitHub accounts: **one vote per account in each category**.

**[Results](https://ai-awards-for-atari.github.io/2026/)** ·
**[Enter a game](https://github.com/ai-awards-for-atari/2026/issues/new?template=entry.yml)** ·
**[All entries](https://github.com/ai-awards-for-atari/2026/issues?q=is%3Aissue+is%3Aopen+label%3Aentry)** ·
**[Rules](RULES.md)**

| What | When (US Pacific) |
|---|---|
| Entries open | Now |
| Entries close | December 14, 2026, 23:59:59 |
| Voting opens | When entries close (the end of December 14) |
| Voting closes | December 23, 2026, 23:59:59 |

**Voting is not open yet.** Entries are locked until then: you can play them, but not 👍 them.
**[Get an email when voting opens](https://github.com/ai-awards-for-atari/2026/issues?q=is%3Aissue+label%3Aannouncement)**: open that issue and click **Subscribe**.

## Enter or nominate

Open the [entry form](https://github.com/ai-awards-for-atari/2026/issues/new?template=entry.yml).
Enter your own game, or nominate a game someone else made.
One issue is one game in one category. Give a download link, the credits, and how much AI was used.
To find 2026 games, see the [lists that ZeroPage Homebrew keeps on AtariAge](RULES.md#finding-2026-games).
A bot checks the entry and puts it on the ballot.

**Never made a game?** Paste [this prompt](prompts/first-game.md) into Claude, ChatGPT or any AI chat.
It interviews you about what you like, suggests three small game ideas, and helps you build one and enter it.

## Vote

From the end of December 14 to December 23 (Pacific time): open an
[entry](https://github.com/ai-awards-for-atari/2026/issues?q=is%3Aissue+is%3Aopen+label%3Aentry)
and click **👍** on its first post. In each category, your newest 👍 is your vote.
Before that, entries are locked and you cannot 👍 them.
Your GitHub account must be older than November 28, 2026.

## Why

The [Atari Homebrew Awards](https://forums.atariage.com/topic/349404-atari-homebrew-awards-history-faq/) celebrated
new Atari games from 2019 to 2026. The 2026 edition was
[cancelled](https://forums.atariage.com/topic/394894-atari-homebrew-awards-cancelled/) because there was no fair way
to decide how much AI is too much. This event keeps the same categories and definitions, lets every game enter,
and asks each entry to tell voters how it used AI.

Not part of, and not endorsed by, Atari, AtariAge or ZeroPage Homebrew.

## How it works

| File | Job |
|---|---|
| [awards.json](awards.json) | Dates and categories |
| [.github/ISSUE_TEMPLATE/entry.yml](.github/ISSUE_TEMPLATE/entry.yml) | Entry form (made by `scripts/build_form.py`) |
| [scripts/check_entry.py](scripts/check_entry.py) | Checks each entry, adds labels, replies |
| [scripts/commands.py](scripts/commands.py) | `/ai` and `/withdraw` comments from developers |
| [scripts/announce.py](scripts/announce.py) | Locks entries outside the voting window; posts "voting is open" and "last day" on the announcement issue (emails subscribers) |
| [scripts/tally.py](scripts/tally.py) | Counts 👍 votes every hour and writes [docs/](docs/) |
| [scripts/setup.sh](scripts/setup.sh) | One-time setup: labels and GitHub Pages |

Check the count yourself:

```sh
GITHUB_TOKEN=$(gh auth token) GITHUB_REPOSITORY=ai-awards-for-atari/2026 python3 scripts/tally.py
```

Code: MIT license.
