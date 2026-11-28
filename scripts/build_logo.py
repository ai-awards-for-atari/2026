#!/usr/bin/env python3
"""Draw the pixel-trophy logo: docs/logo.svg (no background) and docs/logo-avatar.svg."""
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
ART = """\
...............w...
...............w...
..............www..
............wwwwwww
..............www..
...............w...
...............w...
..YYYYYYYYYYYY.....
HHOOOOOOOOOOOOHH...
H.OOOOOOOOOOOO.H...
H.RRRRRRRRRRRR.H...
HHRRRRRRRRRRRRHH...
..MMMMMMMMMMMM.....
...MMMMMMMMMM......
....PPPPPPPP.......
......PPPP.........
.......SS..........
.......SS..........
....BBBBBBBB.......
....BBBBBBBB.......""".splitlines()
COL = {"Y": "#ffd23f", "O": "#f78c1f", "R": "#e8432a", "M": "#b0237f", "P": "#6a1b9a",
       "H": "#f3ead8", "S": "#f3ead8", "B": "#f3ead8", "w": "#ffffff"}


def rects() -> str:
    out = []
    for y, row in enumerate(ART):
        x = 0
        while x < len(row):
            c = row[x]
            if c == ".":
                x += 1
                continue
            w = 1
            while x + w < len(row) and row[x + w] == c:
                w += 1
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="1" fill="{COL[c]}"/>')
            x += w
    return "".join(out)


def main() -> None:
    body = rects()
    (DOCS / "logo.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 21 22" shape-rendering="crispEdges">{body}</svg>\n')
    (DOCS / "logo-avatar.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4.5 -4 28 28" shape-rendering="crispEdges">'
        f'<rect x="-4.5" y="-4" width="28" height="28" fill="#14110f"/>{body}</svg>\n')


if __name__ == "__main__":
    main()
