#!/usr/bin/env python3
"""Write .github/ISSUE_TEMPLATE/entry.yml from awards.json.

Run this again after you change the categories in awards.json.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AWARDS = json.loads((ROOT / "awards.json").read_text())

AI_LEVELS = [
    "No AI",
    "AI-assisted (a person wrote most of it, AI helped)",
    "Mostly AI (AI wrote most of it, a person directed and fixed it)",
    "Fully AI (AI wrote all of it)",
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
        Read [RULES.md](https://github.com/titojankowski/open-homebrew-awards/blob/main/RULES.md) first. AI-made games are welcome.
        Entries close **December 14, 2026 at 23:59:59 PT**. Voting is open now: each 👍 on this issue is a vote.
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
      description: A link to the ROM, disk image or binary that voters can play. For packaging, a link to photos.
    validations:
      required: true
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
      description: You must tell us. It does not change your eligibility. It shows next to your entry.
      options:
{ai}
    validations:
      required: true
  - type: textarea
    id: ai_details
    attributes:
      label: How you used AI
      description: Models, tools, and which parts. Write "none" if you used no AI.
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
        - label: I made this game, or I have permission from the people who made it to enter it.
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
