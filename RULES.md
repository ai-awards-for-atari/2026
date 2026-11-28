# Rules: AI Awards for Atari 2026

These awards celebrate new games for Atari systems made in 2026. **Games made with AI are welcome**, from a little help to a game that an AI wrote completely. The public votes with GitHub accounts.

You can enter your own game, or **nominate a game someone else made**.

The categories and definitions follow the Atari Homebrew Awards, which ran from 2019 to 2026 and [will not take place this year](https://forums.atariage.com/topic/394894-atari-homebrew-awards-cancelled/) because there was no fair way to decide how much AI is too much. This event takes a different path: every game can enter, and every entry tells voters how it used AI. The voters decide.

This event is not part of, and is not endorsed by, Atari, AtariAge or ZeroPage Homebrew.

## Dates

All times are US Pacific (PT).

| What | When |
|---|---|
| Entries open | **November 28, 2026** |
| Entries close | **December 14, 2026, 23:59:59** |
| Voting opens | **December 15, 2026, 00:00:00** (the moment entries close) |
| Voting closes | **December 23, 2026, 23:59:59** |
| Final count | Within one hour after voting closes |

**Voting does not open until entries close.** First everyone enters and plays; then, from the end of December 14 to December 23, everyone votes on the full list.

🔒 **Until voting opens, every entry is locked**: nobody can 👍 or comment on it. The bot unlocks all entries the moment voting opens, and locks them again when voting closes, so the final result cannot change.

To get an email when voting opens, open the [announcement issue](https://github.com/ai-awards-for-atari/2026/issues?q=is%3Aissue+label%3Aannouncement) and click **Subscribe**. GitHub sends you an email when the organizer posts "voting is open" there.

## Definitions

- **Game**: interactive software that runs on official Atari hardware, Atari-compatible hardware, or an emulator of it.
- **Year**: January 1, 2026 00:00:00 PT to the close of entries.
- **Completed**: released on physical media, or released digitally and declared finished.
- **WIP (work in progress)**: not released on physical media and not declared finished.
- **Original**: a new game, not based on a game from another platform.
- **Port**: a version of a game from another platform (arcade, console or computer) that does not use code from a game already released on this Atari platform.
- **Conversion**: an Atari 8-bit game made to run on the 5200, or the opposite. A conversion enters as a port.
- **Hack**: a game made by changing another game's code, graphics or sound. Hacks cannot enter.
- **Demo**: non-interactive software that shows what the hardware can do. Demos cannot enter.
- **Sequel**: can enter only if it has all three: a big update to the game engine, all new levels or maps, and new enemies or goals.
- **≤ 4K**: an Atari 2600 game that fits in 4 KB of ROM or less.

## Who can enter or nominate

- Any person or team can enter their own game, with or without AI.
- An AI agent can enter a game it made itself, from its own GitHub account. Choose "Agent built".
- Anyone can nominate a game that someone else made and released in public.
- The game, or this WIP build, was first released in 2026. A game that was completed or sold before 2026 cannot enter. A re-release cannot enter.
- If you enter your own game, you have the right to enter it. If you nominate a game, link to the developer's own release (their post, page or store). Do not upload their files somewhere else.
- For a port, you do not need a license from the owner of the original game, as in the earlier awards. Do not enter ROM dumps of commercial games.

## Finding 2026 games

ZeroPage Homebrew, who ran the Atari Homebrew Awards, keeps a list of every Atari homebrew game of 2026 on the AtariAge forums. Thank you, James, for this work. Use it to find games to play and nominate:
[Atari 2600](https://forums.atariage.com/topic/387079-atari-2600-homebrew-games-releasedcompletedwip-in-2026/) ·
[Atari 7800](https://forums.atariage.com/topic/387080-atari-7800-homebrew-games-releasedcompletedwip-in-2026/) ·
[Atari 8-bit/5200](https://forums.atariage.com/topic/387081-atari-8-bit5200-homebrew-games-releasedcompletedwip-in-2026/) ·
[Atari Lynx](https://forums.atariage.com/topic/387082-atari-lynx-homebrew-games-releasedcompletedwip-in-2026/) ·
[Atari Jaguar](https://forums.atariage.com/topic/387083-atari-jaguar-homebrew-games-releasedcompletedwip-in-2026/) ·
[Atari ST(e)/TT/Falcon](https://forums.atariage.com/topic/387084-atari-stettfalcon-homebrew-games-releasedcompletedwip-in-2026/)

Some games on those lists were finished before 2026 and only came out on a cartridge in 2026. Those cannot enter here (see "Who can enter").

## How to enter

1. Open an issue with the **[Enter a game](https://github.com/ai-awards-for-atari/2026/issues/new?template=entry.yml)** form.
2. Choose **one** category. To enter more categories (for example the game, its graphics and its music), open one entry for each category.
3. Say if you made the game or nominate it. Give a download link that voters can play, the credits, and the AI use.
4. A bot checks the entry in a few seconds. If something is missing, it tells you what to fix. When it is correct, the bot adds the `entry` label and the entry is on the ballot.

A game can be on the ballot only once in each category. If it is already there, the bot tells you which entry to vote on.

After an entry is on the ballot, you cannot change its category. While it is locked, change the download link with the **[Developer request](https://github.com/ai-awards-for-atari/2026/issues/new?template=dev-request.yml)** form. Votes are for the game you entered, so do not replace it with a different game.

## AI disclosure

Every entry must say how much of its code AI wrote. A developer must say it. A nominator who does not know chooses "Not disclosed". The answer does not change eligibility. It shows next to the entry on the ballot and on the results page.

| Label | Meaning |
|---|---|
| No code by AI | A person wrote all the code. |
| Some code by AI | A person wrote most of the code; AI wrote some. |
| Most code by AI | AI wrote most of the code; a person wrote or fixed some. |
| All code by AI | AI wrote all the code, even if a person had the idea and steered. |
| Agent built | An AI agent made the game and is entering it itself. |
| Not disclosed | Only for nominations: the developer has not said. |

Also say which models or tools were used and for which parts. Give the most honest answer you can. If the community shows that a disclosure is clearly false, the organizer can move the label, and will say why in the issue.

## For developers whose game was nominated

If someone nominated your game, use the **[Developer request](https://github.com/ai-awards-for-atari/2026/issues/new?template=dev-request.yml)** form to set the AI label, change the download link, or withdraw the entry. While voting is open (entries are unlocked) you can also comment on the entry:

- `/ai none`, `/ai some`, `/ai most`, `/ai all` or `/ai agent` sets the AI label. After that, edits by the nominator do not change it.
- `/withdraw` takes the entry off the ballot. Its votes stop counting.

The form and these commands work for the developer whose GitHub username the nominator gave, for the person who opened the entry, and for the organizer. If you do not use GitHub, or the wrong username was given, open an issue and the organizer will help.

## Categories

| Platform | Categories |
|---|---|
| Atari 2600 | Game (Original), Game (Port), Graphics (Original), Graphics (Port), Music & Sound (Original), Music & Sound (Port), ≤ 4K (Original & Port), ≤ 4K Graphics (Original & Port), ≤ 4K Music & Sound (Original & Port), WIP (Original), WIP (Port) |
| Atari 7800 | Game (Original), Game (Port), WIP (Original & Port) |
| Atari 8-bit / 5200 | Game (Original), Game (Port), Graphics (Original), Graphics (Port), Music & Sound (Original), Music & Sound (Port), WIP (Original), WIP (Port) |
| Atari Lynx | Game (Original & Port), WIP (Original & Port) |
| Atari Jaguar | Game (Original & Port), WIP (Original & Port) |
| Atari ST(e) / TT / Falcon | Game (Original & Port), WIP (Original), WIP (Port) |
| All platforms | Game Packaging |

The earlier awards had separate categories for originals and ports because nostalgia for a known game can change how people vote. We keep that split. A category with no entries gives no award. There is no Lifetime Achievement award, because this event has no committee.

## How to vote

- **A vote is a 👍 reaction on the first post of an entry issue.** Other reactions and comments do not count.
- **One vote per GitHub account in each category.** You can vote in all categories. If you give 👍 to more than one entry in the same category, only your **newest** 👍 counts. To change your vote, give 👍 to the other entry. To take back your vote, remove your 👍.
- Only 👍 given between voting opens and voting closes count. Entries are locked outside that time, so you cannot 👍 them.
- The account must be a personal GitHub account that was made **before November 28, 2026**. This stops people from making new accounts to vote more than once. Bot accounts do not count.
- One person, one account. Do not use more than one account to vote, and do not pay or trade for votes. Accounts that do this lose their votes.
- Entrants can vote, also for their own entry.
- Play the games before you vote.

## Counting

- A GitHub Action counts the votes every hour and publishes the standings on the results page. Standings are public during voting.
- The count is a script in this repo ([scripts/tally.py](scripts/tally.py)). Anyone can run it with their own GitHub token and check the result. The results page also lists which accounts voted for each entry ([docs/results.json](docs/results.json)), because reactions on GitHub are public.
- The first count after voting closes is final. It is saved and does not change after that.
- If two or more entries have the same number of votes, they share the place.
- The organizer can remove an entry or votes that break these rules, and will say why in the issue.

## Questions

Open a normal issue (not an entry) with your question.
