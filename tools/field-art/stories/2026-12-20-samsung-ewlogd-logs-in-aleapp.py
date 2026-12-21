"""Samsung logs in ALEAPP. A phone with its log running out of it, one line marked."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import CORAL, GREY, INK, PAPER, Drawing, rounded  # noqa: E402

d = Drawing("slog", "A phone lying flat with a long strip of log lines running out of it, one line marked")
PW, PH = 118, 206
phone = rounded(0, 0, PW, PH, 15)
top = (238, 62)

# The strip runs out from under the phone's right edge.
SX, SY, SW, SH = 60, 44, 316, 118
strip = f"M{SX} {SY}H{SX + SW}l-7 9.8 7 9.8-7 9.8 7 9.8-7 9.8 7 9.8-7 9.8 7 9.8-7 9.8 7 9.8-7 9.8 7 10.2H{SX}Z"
low = (top[0], top[1] + 14)
d.shadow((low[0], low[1] + 20), strip)
d.plane((low[0], low[1] + 3), f'<path d="{strip}" fill="{INK}" stroke="{INK}" stroke-width="1.9"/>')

# Log lines read across the strip: a time, then the entry.
HOT = 4
rows = []
for i, length in enumerate((54, 72, 40, 62, 70, 48, 66, 36, 58)):
    x = 138 + i * 25
    color, width = (CORAL, 5) if i == HOT else (INK, 1.7)
    rows.append(f'<path d="M{x} {SY + 11}v20" stroke="{CORAL if i == HOT else GREY}" stroke-width="{width}" fill="none"/>'
                f'<path d="M{x} {SY + 39}v{length}" stroke="{color}" stroke-width="{width}" fill="none"/>')
d.plane(low, f'<path d="{strip}" fill="{PAPER}" stroke="{INK}" stroke-width="1.9"/>{"".join(rows)}')

# The phone.
d.shadow((top[0], top[1] + 32), phone)
screen = (f'<path d="{rounded(7, 7, PW - 14, PH - 14, 9)}" fill="{PAPER}" stroke="{INK}" stroke-width="1.6"/>'
          f'<circle cx="{PW / 2}" cy="17" r="3.4" fill="{INK}" stroke="none"/>'
          f'<path d="M{PW / 2 - 17} {PH - 14}h34" stroke="{INK}" stroke-width="2.4" fill="none"/>'
          + "".join(f'<path d="{rounded(19 + c * 29, 44 + r * 30, 21, 21, 5)}" fill="{"url(#slog-hatch)" if (r, c) in ((0, 1), (2, 0), (3, 2)) else PAPER}" stroke="{INK}" stroke-width="1.5"/>'
                    for r in range(4) for c in range(3)))
d.slab(top, phone, 12, screen)

mark = d.at(low, 138 + HOT * 25, SY + 11)
d.callout([mark, (mark[0] + 34, mark[1] - 40), (mark[0] + 190, mark[1] - 40)], "Airplane mode on", (mark[0] + 190, mark[1] - 48), "end")

if __name__ == "__main__":
    out = Path(__file__).with_suffix(".svg")
    out.write_text(d.svg())
    print(out, len(d.svg()), "bytes")
