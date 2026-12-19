"""The look of the mailing list emails, shared by both mailer scripts.

The emails follow the site's field guide style (css/field.css) and the link cards
drawn by tools/og-cards/generate.mjs: paper, ink and one coral accent, a serif
headline, mono kickers and bylines. Email clients do not load the site's fonts, so
each family falls back to a system font that is close to it. Everything is inline
and table based, because that is what Outlook and Gmail render.
"""

from __future__ import annotations

import html
from datetime import date, datetime

SITE = "https://leapps.org"

PAPER = "#faf9f4"
INK = "#152633"
MUTED = "#52616a"
SOFT = "#48535c"
STROKE = "#c6cac7"
CORAL = "#c23a20"

SERIF = "Newsreader, Georgia, 'Times New Roman', serif"
SANS = "'DM Sans', Arial, Helvetica, sans-serif"
MONO = "'IBM Plex Mono', Menlo, Consolas, 'Courier New', monospace"

MARK_URL = f"{SITE}/img/field-guide/mark.png"

# Tool tag to the label shown in the kicker. The first tool tag in a post wins.
# Same list as TOOLS in tools/og-cards/generate.mjs, so the email and its card agree.
TOOLS = {
    "ileapp": "iLEAPP",
    "aleapp": "ALEAPP",
    "rleapp": "RLEAPP",
    "vleapp": "VLEAPP",
    "dleapp": "DLEAPP",
    "gleapp": "GLEAPP",
    "batch": "Batch LEAPP",
    "lava": "LAVA",
    "kdl": "KDL",
    "appwalk": "AppWalk",
}


def tool_for(tags) -> str | None:
    for tag in tags if isinstance(tags, list) else []:
        label = TOOLS.get(str(tag).lower())
        if label:
            return label
    return None


def long_date(value) -> str:
    """December 5, 2026, the way the link cards print a date."""
    if isinstance(value, datetime):
        value = value.date()
    if not isinstance(value, date):
        try:
            value = date.fromisoformat(str(value))
        except ValueError:
            return str(value)
    return f"{value:%B} {value.day}, {value.year}"


def kicker(text: str, size: int = 12) -> str:
    return (f'<p style="margin:0 0 10px; font-family:{MONO}; font-size:{size}px; line-height:1.5; '
            f'letter-spacing:1px; text-transform:uppercase; color:{CORAL};">{html.escape(text)}</p>')


def button(href: str, label: str) -> str:
    """A coral button that keeps its padding in Outlook, which ignores padding on links."""
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
            f'<td bgcolor="{CORAL}" style="border-radius:5px; mso-padding-alt:13px 24px;">'
            f'<a href="{href}" style="display:inline-block; padding:13px 24px; font-family:{SANS}; '
            f'font-size:15px; font-weight:600; line-height:1; color:#ffffff; text-decoration:none; '
            f'border-radius:5px;">{html.escape(label)}</a></td></tr></table>')


def page(*, title: str, preheader: str, label: str, body: str) -> str:
    """The whole email: header with the mark and a kicker, the body, then the footer."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="color-scheme" content="light" />
<meta name="supported-color-schemes" content="light" />
<title>{html.escape(title)}</title>
</head>
<body style="margin:0; padding:0; background:{PAPER}; color:{INK}; -webkit-text-size-adjust:100%;">
<div style="display:none; max-height:0; overflow:hidden; opacity:0; color:{PAPER};">{html.escape(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{PAPER}" style="background:{PAPER};">
<tr><td align="center" style="padding:28px 16px 40px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%; max-width:600px; table-layout:fixed; word-wrap:break-word; overflow-wrap:anywhere;">
  <tr><td style="padding:0 0 18px; border-bottom:1px solid {STROKE};">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>
      <td style="vertical-align:middle;">
        <a href="{SITE}" style="text-decoration:none; color:{INK};">
          <img src="{MARK_URL}" width="28" height="28" alt="" style="display:inline-block; vertical-align:middle; border:0; width:28px; height:28px;" />
          <span style="vertical-align:middle; font-family:{SANS}; font-size:22px; font-weight:800; letter-spacing:-0.5px; color:{INK};">&nbsp;LEAPPs</span>
        </a>
      </td>
      <td align="right" style="vertical-align:middle; font-family:{MONO}; font-size:12px; letter-spacing:1px; text-transform:uppercase; color:{CORAL};">{html.escape(label)}</td>
    </tr></table>
  </td></tr>
  {body}
  <tr><td style="padding:22px 0 0; border-top:1px solid {STROKE}; font-family:{MONO}; font-size:12px; line-height:1.7; color:{MUTED};">
    You are receiving this because you subscribed to the LEAPPs mailing list at
    <a href="{SITE}/mailing" style="color:{CORAL}; text-decoration:underline;">leapps.org</a>.<br />
    <a href="[[UNSUB_LINK_EN]]" style="color:{MUTED};">Unsubscribe</a>
  </td></tr>
</table>
</td></tr>
</table>
</body>
</html>"""
