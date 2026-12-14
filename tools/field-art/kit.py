"""Parts for the blog's featured drawings, so every one looks like the same hand drew it.

The rules:
  - One object from the post, lying on a tilted plane over a grid of small crosses.
  - Four colors only. css/field.css recolors these exact values for the dark theme.
  - Thin ink lines, hatching for shadow, flat paper for surfaces. No gradients, no photos.
  - Coral marks the one thing the post is about. Its label names something real from the post.
  - viewBox 630 x 410. Every id starts with the drawing's name, so two can share a page.

Run a story file to write its SVG: python3 tools/field-art/stories/<name>.py
"""
INK, PAPER, GREY, CORAL = "#152633", "#faf9f4", "#64727a", "#c43d24"


class Drawing:
    # One unit along the plane's x and y axes, in page units.
    X, Y = (.94, .47), (-.74, .52)

    def __init__(self, name, label):
        self.name, self.label, self.body = name, label, []

    def add(self, svg):
        self.body.append(svg)

    def at(self, origin, x, y):
        """Page position of a point on the plane whose corner is at origin."""
        return (origin[0] + x * self.X[0] + y * self.Y[0], origin[1] + x * self.X[1] + y * self.Y[1])

    def plane(self, origin, svg):
        self.add(f'<g transform="matrix({self.X[0]} {self.X[1]} {self.Y[0]} {self.Y[1]} {origin[0]} {origin[1]})">{svg}</g>')

    def slab(self, origin, outline, depth=8, inside="", width=1.9):
        """A thick sheet: hatched-edge side, then the paper face with its contents."""
        for drop, fill in ((depth, INK), (depth - 2, PAPER)):
            for step in (drop, drop / 2):
                self.plane((origin[0], origin[1] + step), f'<path d="{outline}" fill="{fill}" stroke="{INK}" stroke-width="{width}"/>')
        self.plane(origin, f'<path d="{outline}" fill="{PAPER}" stroke="{INK}" stroke-width="{width}"/>{inside}')

    def shadow(self, origin, outline):
        self.plane(origin, f'<path d="{outline}" fill="url(#{self.name}-hatch)" stroke="none"/>')

    def callout(self, points, text, text_at, anchor="start"):
        """The coral leader line and its label."""
        self.add(f'<path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in points)}" fill="none" stroke="{CORAL}" stroke-width="1.4"/>'
                 f'<text x="{text_at[0]}" y="{text_at[1]}" text-anchor="{anchor}" fill="{CORAL}" stroke="none" font-family="IBM Plex Mono, monospace" font-size="16">{text}</text>')

    def svg(self):
        n = self.name
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 630 410" aria-label="{self.label}" role="img"><defs>'
                f'<pattern id="{n}-hatch" patternUnits="userSpaceOnUse" width="4" height="4" patternTransform="rotate(38)"><path d="M1 0V4" stroke="{INK}" stroke-width=".85"/></pattern>'
                f'<pattern id="{n}-cross" patternUnits="userSpaceOnUse" width="31" height="31"><path d="M15 12v6m-3-3h6" stroke="{INK}" stroke-width="1" opacity=".24"/></pattern></defs>'
                f'<rect width="630" height="410" fill="url(#{n}-cross)"/>'
                f'<g stroke-linejoin="round" stroke-linecap="round">{"".join(self.body)}</g></svg>\n')


def rounded(x, y, w, h, r):
    return f"M{x + r} {y}H{x + w - r}Q{x + w} {y} {x + w} {y + r}V{y + h - r}Q{x + w} {y + h} {x + w - r} {y + h}H{x + r}Q{x} {y + h} {x} {y + h - r}V{y + r}Q{x} {y} {x + r} {y}Z"
