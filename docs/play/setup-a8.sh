#!/bin/sh
# Copies the jsA8E emulator (GPL-2, pinned commit) and the free Altirra ROMs into docs/play/a8/,
# then points its page at our player (../a8-play.js, ../player.css) and drops the CDN zip library.
# Usage: sh docs/play/setup-a8.sh <jsA8E folder> <folder with ALTIRRAOS-XL.ROM and ALTIRRA-BASIC.ROM> <commit sha>
set -eu
J="$1"; R="$2"; SHA="$3"
cd "$(dirname "$0")"
E=a8
rm -rf "$E"
mkdir -p "$E/roms"
cp -R "$J/js" "$E/js"
cp "$J/style.css" "$J/version.json" "$J/emulator_worker.js" "$J/a8e.webp" "$J/index.html" "$E/"
cp "$J/../LICENSE" "$E/LICENSE-GPL-2.txt"
cp "$R/ALTIRRAOS-XL.ROM" "$R/ALTIRRA-BASIC.ROM" "$E/roms/"
cp ROMS-NOTICE.txt "$E/roms/NOTICE.txt"
sed "s/@SHA@/$SHA/g" A8-SOURCE.md > "$E/SOURCE.md"
# page: no CDN script; our styles and player script
grep -v 'cdn.jsdelivr.net/npm/fflate' "$E/index.html" \
  | sed 's#</head>#<link rel="stylesheet" href="../player.css"></head>#' \
  | sed 's#</body>#<script src="../a8-play.js"></script></body>#' > "$E/index.tmp"
mv "$E/index.tmp" "$E/index.html"
echo "jsA8E $SHA copied to docs/play/a8"
