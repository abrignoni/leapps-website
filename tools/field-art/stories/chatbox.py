"""So your tool has a chatbox. Now what? A chat answer, and the report row it came from."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import CORAL, GREY, INK, PAPER, Drawing, rounded  # noqa: E402

d = Drawing("chatbox", "A chat bubble above a stack of report pages, with a line from the answer to one row")
W, H = 276, 206
sheet = rounded(0, 0, W, H, 9)
top = (282, 130)
bar = lambda x, y, w, c=INK, t=2.6: f'<path d="M{x} {y}h{w}" stroke="{c}" stroke-width="{t}" fill="none"/>'

d.shadow((top[0], top[1] + 40), sheet)
for lift in (26, 13):
    d.slab((top[0], top[1] + lift), sheet, 6)

# The report page: a header band, columns, and eight rows. Row 4 is the one that matters.
page = f'<path d="M0 30V9Q0 0 9 0H{W - 9}Q{W} 0 {W} 9V30Z" fill="{INK}" stroke="{INK}"/>'
page += ''.join(bar(x, 15.5, w, PAPER, 3) for x, w in ((14, 12), (46, 52), (124, 84), (218, 42)))
widths = [(44, 118, 40), (50, 92, 52), (38, 104, 34), (48, 88, 46), (52, 112, 38), (40, 84, 50), (46, 100, 42), (36, 78, 48)]
for i, (a, b, c) in enumerate(widths):
    y = 30 + i * 22
    hot = i == 3
    if hot:
        page += f'<path d="M0 {y}H{W}V{y + 22}H0Z" fill="{CORAL}" stroke="{CORAL}"/>'
    ink, soft = (PAPER, PAPER) if hot else (INK, GREY)
    page += bar(14, y + 11, 8, ink) + bar(46, y + 11, a, soft) + bar(124, y + 11, b * .8, ink) + bar(218, y + 11, c, soft)
    if i < 7:
        page += f'<path d="M0 {y + 22}H{W}" stroke="{INK}" stroke-width=".8" fill="none"/>'
page += ''.join(f'<path d="M{x} 30V{H}" stroke="{INK}" stroke-width=".8" fill="none"/>' for x in (34, 112, 206))
d.slab(top, sheet, 7, page)

# The chat bubble floats over the page. Its tail points at the reader's side.
bub = (312, 12)
BW, BH = 190, 116
bubble = (f"M16 0H{BW - 16}Q{BW} 0 {BW} 16V{BH - 16}Q{BW} {BH} {BW - 16} {BH}H70L44 {BH + 27} 40 {BH}H16Q0 {BH} 0 {BH - 16}V16Q0 0 16 0Z")
mid = 30 + 3 * 22 + 11
inside = (bar(20, 24, 92, INK, 4) + bar(20, 41, 150, GREY, 2.6) + bar(20, 54, 128, GREY, 2.6)
          + f'<path d="{rounded(20, 70, 156, 34, 5)}" fill="none" stroke="{CORAL}" stroke-width="2.2"/>' + bar(32, 87, 74, CORAL, 3.4)
          + f'<circle cx="150" cy="87" r="8" fill="{CORAL}" stroke="none"/>')
d.slab(bub, bubble, 9, inside, 2.1)
a = d.at(bub, 150, 87)
row = d.at(top, (a[0] - top[0] - mid * d.Y[0]) / d.X[0], mid)
d.add(f'<path d="M{a[0]:.1f} {a[1]:.1f}V{row[1]:.1f}" fill="none" stroke="{PAPER}" stroke-width="5"/>'
      f'<path d="M{a[0]:.1f} {a[1]:.1f}V{row[1]:.1f}" fill="none" stroke="{CORAL}" stroke-width="2.4" stroke-dasharray="5 6"/>')

r4 = d.at(top, 0, 30 + 3 * 22 + 11)
d.callout([r4, (r4[0] - 30, r4[1] - 34), (r4[0] - 112, r4[1] - 34)], "Row 4", (r4[0] - 112, r4[1] - 42))

if __name__ == "__main__":
    out = Path(__file__).with_suffix(".svg")
    out.write_text(d.svg())
    print(out, len(d.svg()), "bytes")
