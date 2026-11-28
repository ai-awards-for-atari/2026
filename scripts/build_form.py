#!/usr/bin/env python3
"""Write .github/ISSUE_TEMPLATE/entry.yml from awards.json.

Run this again after you change the categories in awards.json.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AWARDS = json.loads((ROOT / "awards.json").read_text())

AI_LEVELS = [
    "No code by AI",
    "Some code by AI",
    "Most code by AI",
    "All code by AI",
    "Agent built (an AI agent made this game and is entering it)",
    "Not disclosed (only for a nomination, when the developer has not said)",
]


def q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def main() -> None:
    cats = "\n".join(f"        - {q(c['name'])}" for c in AWARDS["categories"])
    ai = "\n".join(f"        - {q(a)}" for a in AI_LEVELS)
    form = f"""name: Enter a game
description: Put one game in one category. To enter more categories, open one entry for each.
title: "[Entry] "
labels: ["entry-pending"]
body:
  - type: markdown
    attributes:
      value: |
        Read [RULES.md](https://github.com/ai-awards-for-atari/2026/blob/main/RULES.md) first. AI-made games are welcome.
        You can enter your own game, or nominate a game someone else made.
        To find 2026 games, see the lists that ZeroPage Homebrew keeps on AtariAge:
        [2600](https://forums.atariage.com/topic/387079-atari-2600-homebrew-games-releasedcompletedwip-in-2026/) ·
        [7800](https://forums.atariage.com/topic/387080-atari-7800-homebrew-games-releasedcompletedwip-in-2026/) ·
        [8-bit/5200](https://forums.atariage.com/topic/387081-atari-8-bit5200-homebrew-games-releasedcompletedwip-in-2026/) ·
        [Lynx](https://forums.atariage.com/topic/387082-atari-lynx-homebrew-games-releasedcompletedwip-in-2026/) ·
        [Jaguar](https://forums.atariage.com/topic/387083-atari-jaguar-homebrew-games-releasedcompletedwip-in-2026/) ·
        [ST](https://forums.atariage.com/topic/387084-atari-stettfalcon-homebrew-games-releasedcompletedwip-in-2026/)
        Entries close **December 14, 2026 at 23:59:59 PT**. Voting opens when entries close (the end of December 14) and runs to December 23.
        Change the title to `[Entry] Game Name`.
  - type: dropdown
    id: category
    attributes:
      label: Category
      description: One category for each entry. You cannot change it later.
      options:
{cats}
    validations:
      required: true
  - type: dropdown
    id: who
    attributes:
      label: Who is entering?
      options:
        - "I made this game (or I am on its team)"
        - "I am nominating a game someone else made"
    validations:
      required: true
  - type: input
    id: developer_github
    attributes:
      label: Developer's GitHub username (for a nomination, optional)
      description: If the developer has a GitHub account, give it. The bot tells them, and they can confirm the AI use or withdraw the entry.
      placeholder: "octocat"
  - type: input
    id: game
    attributes:
      label: Game name
    validations:
      required: true
  - type: input
    id: credits
    attributes:
      label: Credits
      description: Who made it (people, and AI models or tools if you used them).
      placeholder: "Code: Jane Doe + Claude. Graphics: Sam. Music: Jane Doe."
    validations:
      required: true
  - type: dropdown
    id: status
    attributes:
      label: Status
      options:
        - "Completed"
        - "WIP (work in progress)"
    validations:
      required: true
  - type: input
    id: released
    attributes:
      label: First release date
      description: The date this game (or this WIP build) first came out. Format YYYY-MM-DD. It must be in 2026.
      placeholder: "2026-11-30"
    validations:
      required: true
  - type: input
    id: download
    attributes:
      label: Download link
      description: A link to the ROM, disk image or binary that voters can play. For packaging, a link to photos. For a nomination, link to the developer's own release post or page. Do not upload their files somewhere else.
    validations:
      required: true
  - type: input
    id: play_file
    attributes:
      label: Game file for browser play (optional)
      description: A direct link to the game file itself (.xex or .atr for now; more systems soon). With the box below ticked, the site keeps a copy so people can click Play.
      placeholder: "https://github.com/you/game/releases/download/v1.0/game.xex"
  - type: checkboxes
    id: play_ok
    attributes:
      label: Browser play
      options:
        - label: I made this game, and the site may keep a copy of the file above so people can play it in the browser.
  - type: input
    id: source
    attributes:
      label: Source code link (optional)
  - type: input
    id: runs_on
    attributes:
      label: Tested on
      description: Real hardware, emulator, or both. Give the emulator name and version.
      placeholder: "Stella 7.0 and a real 2600 with a PlusCart"
    validations:
      required: true
  - type: dropdown
    id: ai
    attributes:
      label: AI use
      description: How much of the code AI wrote. Developers must tell us. It does not change eligibility; it shows next to the entry. If you nominate someone else's game and they have not said, choose "Not disclosed".
      options:
{ai}
    validations:
      required: true
  - type: textarea
    id: ai_details
    attributes:
      label: How you used AI
      description: Developers - models, tools, and which parts. Write "none" if you used no AI. Nominators - what the developer said, with a link, or "unknown".
    validations:
      required: true
  - type: textarea
    id: about
    attributes:
      label: About the game
      description: What it is and how to play. Put screenshots or a GIF here.
    validations:
      required: true
  - type: checkboxes
    id: confirm
    attributes:
      label: Confirm
      options:
        - label: If I made this game, I have the right to enter it. If I nominate it, its developer released it in public and I link to their own release.
          required: true
        - label: It is not a hack of another game, a demo, or a re-release of a game from before 2026.
          required: true
        - label: I read RULES.md.
          required: true
"""
    out = ROOT / ".github" / "ISSUE_TEMPLATE" / "entry.yml"
    out.write_text(form)
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
