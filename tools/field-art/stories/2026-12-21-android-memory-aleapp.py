"""Reading Android RAM with ALEAPP. A memory chip with pages lifting out of it, one holding a record."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import CORAL, GREY, INK, PAPER, Drawing, rounded  # noqa: E402

d = Drawing("ram", "A memory chip divided into pages, three of them lifted out, one with a marked record")
W, H = 262, 190
chip = rounded(0, 0, W, H, 7)
top = (282, 124)
COLS, ROWS, CELL, GAP, PAD = 4, 3, 50, 9, 17
cell = lambda c, r: (PAD + c * (CELL + GAP), 11 + r * (CELL + GAP))

d.shadow((top[0], top[1] + 34), chip)

# Leads along the two edges that face the reader: out from the body, then down.
for i in range(9):
    for x, y, dx, dy in ((22 + i * 27, H, 0, 13), (W, 18 + i * 19, 13, 0)):
        a, b = d.at((top[0], top[1] + 9), x, y), d.at((top[0], top[1] + 9), x + dx, y + dy)
        d.add(f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}v11" fill="none" stroke="{INK}" stroke-width="4.2"/>')

# The chip's face is a grid of memory pages. Lifted ones leave a hatched gap.
LIFTED = {(0, 1): 74, (3, 0): 62, (2, 1): 128}
face = ""
for r in range(ROWS):
    for c in range(COLS):
        x, y = cell(c, r)
        gone = (c, r) in LIFTED
        face += f'<path d="{rounded(x, y, CELL, CELL, 3)}" fill="{"url(#ram-hatch)" if gone else PAPER}" stroke="{INK}" stroke-width="1.5"/>'
        if not gone:
            face += "".join(f'<path d="M{x + 9} {y + 13 + k * 12}h{w}" stroke="{GREY}" stroke-width="1.5" fill="none"/>'
                            for k, w in enumerate(((20, 32, 12), (30, 14, 24), (12, 26, 32))[(c + r * 2) % 3]))
d.slab(top, chip, 14, face)

# The lifted pages, back to front, with guide lines down to the gaps they came from.
HOT = (2, 1)
for (c, r), lift in sorted(LIFTED.items(), key=lambda i: sum(i[0])):
    x, y = cell(c, r)
    up = (top[0], top[1] - lift)
    for px, py in ((x, y + CELL), (x + CELL, y + CELL), (x + CELL, y)):
        a, b = d.at(up, px, py), d.at(top, px, py)
        d.add(f'<path d="M{a[0]:.1f} {a[1]:.1f}V{b[1]:.1f}" stroke="{INK}" stroke-width="1" stroke-dasharray="3 4" fill="none"/>')
    lines = ""
    for k, w in enumerate((30, 22, 34, 18)):
        hot = (c, r) == HOT and k == 1
        lines += f'<path d="M{x + 8} {y + 10 + k * 10}h{34 if hot else w}" stroke="{CORAL if hot else INK}" stroke-width="{5 if hot else 1.7}" fill="none"/>'
    d.slab(up, rounded(x, y, CELL, CELL, 3), 5, lines)

x, y = cell(*HOT)
mark = d.at((top[0], top[1] - LIFTED[HOT]), x + 42, y + 20)
d.callout([mark, (mark[0] + 40, mark[1] - 46), (mark[0] + 196, mark[1] - 46)], "An SMS record", (mark[0] + 196, mark[1] - 54), "end")

if __name__ == "__main__":
    out = Path(__file__).with_suffix(".svg")
    out.write_text(d.svg())
    print(out, len(d.svg()), "bytes")
