"""The LEAPPs and LAVA: 2026 in review. People who opened a pull request, one bar a year, 2021 to 2026."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import CORAL, INK, PAPER, Drawing, rounded  # noqa: E402

# Pull request authors per year across the LEAPPs and LAVA, bots left out (counted 18 December 2026).
YEARS = [(2021, 20), (2022, 19), (2023, 23), (2024, 39), (2025, 82), (2026, 123)]

d = Drawing("yir2026", "Six bars standing on a sheet, one for each year from 2021 to 2026, the last and tallest marked")
SW, SH = 300, 96
sheet = rounded(0, 0, SW, SH, 9)
top = (190, 196)

d.shadow((top[0], top[1] + 34), sheet)
d.slab((top[0], top[1] + 14), sheet, 6)

# Year ticks along the front edge of the sheet.
ticks = ''.join(f'<path d="M{26 + i * 46 + 13} {SH - 12}v6" stroke="{INK}" stroke-width="1.4" fill="none"/>' for i in range(len(YEARS)))
d.slab(top, sheet, 7, ticks)

BW, SCALE = 26, 1.75


def lift(p, h):
    return (p[0], p[1] - h)


def poly(points, fill, stroke=INK, width=1.9):
    return f'<path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in points)}Z" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


for i, (year, people) in enumerate(YEARS):
    h = people * SCALE
    x0, y0 = 26 + i * 46, 34
    a, b, c, e = (d.at(top, x0, y0), d.at(top, x0 + BW, y0), d.at(top, x0 + BW, y0 + BW), d.at(top, x0, y0 + BW))
    hot = year == YEARS[-1][0]
    face = CORAL if hot else PAPER
    # The face toward the right takes the hatching, the face toward the reader stays flat.
    d.add(poly([b, c, lift(c, h), lift(b, h)], PAPER))
    d.add(poly([b, c, lift(c, h), lift(b, h)], f"url(#{d.name}-hatch)"))
    d.add(poly([e, c, lift(c, h), lift(e, h)], face))
    d.add(poly([lift(a, h), lift(b, h), lift(c, h), lift(e, h)], face))

a = d.at(top, 26 + 5 * 46, 34)
tip = lift(a, YEARS[-1][1] * SCALE)
d.callout([tip, (tip[0] - 40, tip[1] - 36), (tip[0] - 150, tip[1] - 36)], "123 in 2026", (tip[0] - 150, tip[1] - 44))

if __name__ == "__main__":
    out = Path(__file__).with_suffix(".svg")
    out.write_text(d.svg())
    print(out, len(d.svg()), "bytes")
