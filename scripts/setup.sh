#!/bin/sh
# One-time setup after the repo is on GitHub: labels, Pages, first count.
# Usage: scripts/setup.sh owner/repo
set -eu
REPO="$1"
label() { gh label create "$1" --repo "$REPO" --color "$2" --description "$3" --force; }
label entry 2ea44f "On the ballot: 👍 the first post to vote"
label entry-pending ededed "New entry, not checked yet"
label needs-fix d93f0b "Entry has a problem; edit the issue to fix it"
label late 000000 "Came in after entries closed"
label ai:none c5def5 "No code by AI"
label ai:some 7fb3e8 "Some code by AI"
label ai:most a371f7 "Most code by AI"
label ai:all b0237f "All code by AI"
label ai:agent 5b2c83 "Agent built: an AI agent made and entered the game"
label ai:undisclosed bfbfbf "AI use not disclosed (nomination)"
label ai-confirmed 0e8a16 "The developer confirmed the AI use"
label nominated 5319e7 "Nominated by someone who did not make the game"
label withdrawn 000000 "Taken off the ballot by the developer"
python3 -c 'import json;[print(c["slug"]) for c in json.load(open("awards.json"))["categories"]]' |
  while read -r s; do label "cat:$s" fbca04 "Category"; done
# GitHub Pages from /docs on main
gh api -X POST "repos/$REPO/pages" -f "source[branch]=main" -f "source[path]=/docs" >/dev/null 2>&1 ||
  gh api -X PUT "repos/$REPO/pages" -f "source[branch]=main" -f "source[path]=/docs"
gh repo edit "$REPO" --enable-issues --homepage "https://$(echo "$REPO" | cut -d/ -f1).github.io/$(echo "$REPO" | cut -d/ -f2)/"
gh workflow run tally.yml --repo "$REPO"
echo "Done. Site: https://$(echo "$REPO" | cut -d/ -f1).github.io/$(echo "$REPO" | cut -d/ -f2)/"
