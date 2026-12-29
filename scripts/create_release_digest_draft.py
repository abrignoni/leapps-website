#!/usr/bin/env python3
"""Create a Mailjet campaign draft digesting recent LEAPP tool releases.

Run by hand from .github/workflows/release-mailing-draft.yml when a mailer is
needed. Looks across all tool repos for releases published inside the lookback
window; if there are none it exits quietly, otherwise it creates ONE Mailjet
campaign DRAFT that digests them all, so same-day releases of several tools
become a single email.
Like the blog announcement flow, it never sends: review the draft in the
Mailjet dashboard (Campaigns) and send it from there.

Two modes:
    window   (default) releases published inside the lookback window, set with
             --hours (36 when omitted).
    current  --current, the newest release of every tool regardless of age, for
             a "where the suite stands" mailer that does not depend on several
             tools happening to ship inside one window.

Usage:
    python3 scripts/create_release_digest_draft.py [--dry-run] [--hours N]
    python3 scripts/create_release_digest_draft.py [--dry-run] --current

Environment:
    GITHUB_TOKEN                           optional, raises API rate limits
    MAILJET_API_KEY / MAILJET_API_SECRET   API credentials (unless --dry-run)
    MAILJET_LIST_ID                        numeric contact list ID
    MAILJET_SENDER_EMAIL                   validated sender address in Mailjet
    MAILJET_SENDER_NAME                    sender display name
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from create_mailing_draft import mailjet_post  # noqa: E402
from mail_style import (INK, MONO, MUTED, SANS, SERIF, SITE, SOFT, button,  # noqa: E402
                        kicker, long_date, page)

# (display name, github repo, page and anchor on leapps.org), in the order a digest
# lists them: the suite, its companions, the probes, then the device tools.
TOOLS = (
    ("iLEAPP", "abrignoni/iLEAPP", "releases#section-ileapp"),
    ("ALEAPP", "abrignoni/ALEAPP", "releases#section-aleapp"),
    ("RLEAPP", "abrignoni/RLEAPP", "releases#section-rleapp"),
    ("VLEAPP", "abrignoni/VLEAPP", "releases#section-vleapp"),
    ("DLEAPP", "abrignoni/DLEAPP", "releases#section-dleapp"),
    ("GLEAPP", "abrignoni/GLEAPP", "releases#section-gleapp"),
    ("LAVA", "leapps-org/LAVA-releases", "releases#section-lava"),
    ("LEAPP Launcher", "abrignoni/leapp-launcher", "releases#section-launcher"),
    ("Batch LEAPP", "abrignoni/batch-leapp", "releases#section-batch-leapp"),
    ("GLEAPP Map Downloader", "abrignoni/GLEAPP-MapDownloader", "releases#section-gleapp-map-downloader"),
    ("qnxprobe", "abrignoni/qnxprobe", "probes#section-qnxprobe"),
    ("ewfprobe", "abrignoni/ewfprobe", "probes#section-ewfprobe"),
    ("exoprobe", "abrignoni/exoprobe", "probes#section-exoprobe"),
    ("chromiumcacheprobe", "abrignoni/chromiumcacheprobe", "probes#section-chromiumcacheprobe"),
    ("mediacarve", "abrignoni/mediacarve", "probes#section-mediacarve"),
    ("regfprobe", "abrignoni/regfprobe", "probes#section-regfprobe"),
    ("pstprobe", "abrignoni/pstprobe", "probes#section-pstprobe"),
    ("KDL", "abrignoni/known-data-logger", "device-tools#section-kdl"),
    ("AppWalk", "abrignoni/appwalk", "device-tools#section-appwalk"),
)

NOTES_MAX_CHARS = 700
CURRENT_NOTES_MAX_CHARS = 280
# A tool's section in a release digest lists its release-note items and stops
# at an item boundary once either limit is reached.
SECTION_MAX_ITEMS = 8
SECTION_MAX_CHARS = 1600
# A generated intro longer than this reads as a wall of text, which the
# per-tool sections exist to avoid, so the static intro is used instead.
INTRO_MAX_CHARS = 600


def github_releases(repo: str) -> list:
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/releases?per_page=10",
        headers={"Accept": "application/vnd.github+json"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        print(f"warning: could not list releases for {repo}: HTTP {err.code}",
              file=sys.stderr)
        return []


def recent_releases(hours: int) -> list:
    """Releases across all tools published within the last `hours` hours."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    found = []
    for tool, repo, anchor in TOOLS:
        for release in github_releases(repo):
            if release.get("draft") or release.get("prerelease"):
                continue
            published = datetime.fromisoformat(
                release["published_at"].replace("Z", "+00:00"))
            if published >= cutoff:
                found.append({
                    "tool": tool,
                    "anchor": anchor,
                    "tag": release.get("tag_name", ""),
                    "name": release.get("name") or release.get("tag_name", ""),
                    "notes": release.get("body") or "",
                    "url": release.get("html_url") or "",
                    "published": published,
                })
    rank = {tool: i for i, (tool, _, _) in enumerate(TOOLS)}
    found.sort(key=lambda r: (rank[r["tool"]], r["published"]))
    return found


def latest_release_per_tool() -> list:
    """The newest published release of every tool, in suite order.

    Unlike recent_releases() this ignores age entirely, so a tool that last
    shipped months ago still appears with its current version. Tools with no
    published release are skipped and named on stderr rather than silently
    dropped.
    """
    found = []
    for tool, repo, anchor_id in TOOLS:
        published_releases = []
        for release in github_releases(repo):
            if release.get("draft") or release.get("prerelease"):
                continue
            published_releases.append((
                datetime.fromisoformat(
                    release["published_at"].replace("Z", "+00:00")),
                release,
            ))
        if not published_releases:
            print(f"warning: no published release found for {tool} ({repo})",
                  file=sys.stderr)
            continue
        published, release = max(published_releases, key=lambda pair: pair[0])
        found.append({
            "tool": tool,
            "anchor": anchor_id,
            "tag": release.get("tag_name", ""),
            "name": release.get("name") or release.get("tag_name", ""),
            "notes": release.get("body") or "",
            "url": release.get("html_url") or "",
            "published": published,
        })
    return found


def notes_excerpt(markdown: str, max_chars: int = NOTES_MAX_CHARS) -> str:
    """Crude markdown -> short plain text for the email body."""
    text = re.sub(r"```.*?```", "", markdown, flags=re.DOTALL)      # code blocks
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)                # images
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)            # links -> text
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)      # headings
    text = re.sub(r"[*_`]", "", text)                               # emphasis
    text = re.sub(r"\r\n", "\n", text).strip()
    if len(text) > max_chars:
        text = text[:max_chars].rsplit(None, 1)[0] + " …"
    return text


_HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)\s*$")
_RULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
_FIRST_CONTRIBUTION = re.compile(r"@([A-Za-z0-9-]+) made their first contribution")
_BOLD_LEAD = re.compile(r"^\*\*(.+?)\*\*\s*(.*)$")
_COLON_LEAD = re.compile(r"^([^:]{2,60}:)\s+(\S.*)$")
_HTML_TAG_LINE = re.compile(r"^\s*(</?details\b[^>]*>|<summary\b.*|</summary>)\s*$", re.IGNORECASE)
_TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
# "...; before, only the log did" compares with the last version. The email
# says what a release does now.
_BEFORE_CLAUSE = re.compile(r"[;,]\s*before,.*$", re.IGNORECASE)
# Sections the email leaves out whole: the list of cases to run again, the
# summary that repeats it, sections about corrected output, and download help.
_SKIPPED_SECTION = re.compile(
    r"\brun again\b|^in short$|\b(?:were|was) (?:missing|wrong)\b|\bwho sent\b"
    r"|\bvalues that changed\b|\bshow (?:it|them) right\b"
    r"|^which file\b|^check the download\b|^first launch$|^assets$", re.IGNORECASE)
# The email does not describe wrong or missing output. An item that reads that
# way is left out, and the section links to the full notes. The list is broad on
# purpose: leaving out a harmless item costs less than keeping one of these.
_OUTPUT_PROBLEM = re.compile(
    r"\b(?:no longer|missing|missed|misses|wrong|wrongly|incorrect(?:ly)?|correct(?:ly|ed)?|right"
    r"|lost|lose[sd]?|dropped|skipped|passed over|left out|mixed|scrambled|blank|empty|emptie[sd]"
    r"|damaged|corrupt(?:ed)?|broken|repeated|made-up|bug|fix(?:e[sd])?|used to"
    r"|run (?:it |them |the case )?again|re-?run|older reports?|look again"
    r"|(?:gave|give|returned|read) (?:no|few|nothing)|came out|cut short|counts? drop"
    r"|(?:was|were|could|never) (?:shown|show|showed|stored)|stopped|did not|instead of"
    r"|as UTC|previously|before)\b", re.IGNORECASE)
# An item that opens like this leans on the item above it.
_LEANS_ON_PREVIOUS = re.compile(r"^(?:this|these|those|they|it)\b", re.IGNORECASE)
_PLAIN_HEADING = "Also in this release"
_SECURITY = re.compile(r"^\W*security\b", re.IGNORECASE)
_SECURITY_SECTION = re.compile(r"^\W*security(?: (?:fix(?:es)?|updates?))?\W*$", re.IGNORECASE)
# Headings that only announce the list below them.
_QUIET_HEADINGS = {"what's changed", "what's new", "changes", "changelog"}


def clean_inline(text: str) -> str:
    """Markdown inline syntax to plain text, keeping names like raw_image intact."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)                # images
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)            # links -> text
    text = re.sub(r"\s*\bin\s+<?https?://\S+", "", text)            # "... in <PR url>"
    text = re.sub(r"<?https?://\S+", "", text)                      # other bare URLs
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)                 # bold
    text = re.sub(r"(?<!\w)[*_](\S(?:.*?\S)?)[*_](?!\w)", r"\1", text)  # italics
    return re.sub(r"\s{2,}", " ", text.replace("`", "")).strip()


def shorten(text: str, limit: int) -> str:
    """Cut text at a word boundary, marking the cut."""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(None, 1)[0].rstrip(",;:") + " …"


def split_label(item: str) -> tuple[str, str]:
    """A release-note item's lead label, such as "GUI:" or **Coverage reports:**."""
    bold = _BOLD_LEAD.match(item)
    if bold:
        return clean_inline(bold.group(1)), clean_inline(bold.group(2))
    text = clean_inline(item)
    colon = _COLON_LEAD.match(text)
    if colon and len(colon.group(1).split()) <= 6:
        return colon.group(1), colon.group(2)
    return "", text


def notes_blocks(markdown: str) -> tuple[list, list]:
    """Split release notes into render blocks and first-time contributors.

    Blocks are ("item", label, text) for list items, ("para", "", text) for
    prose, ("head", "", text) for subheadings and ("table", "", "") for a table
    row, whose text the email does not carry. A line under a list item that
    has no blank line between them belongs to that item. The leading "# Tool vX"
    title repeats the section heading and the "Full Changelog" line only
    points at GitHub, so both are dropped, and "@user made their first
    contribution" lines become handles rather than items.
    """
    text = re.sub(r"```.*?```", "", markdown or "", flags=re.DOTALL)
    blocks, contributors, para, item = [], [], [], []

    def flush():
        if item:
            label, body = split_label(" ".join(item))
            if label or body:
                blocks.append(("item", label, body))
            item.clear()
        joined = clean_inline(" ".join(para))
        if joined:
            blocks.append(("para", "", joined))
        para.clear()

    for line in text.replace("\r\n", "\n").split("\n"):
        if not line.strip() or _RULE.match(line) or "Full Changelog" in line \
                or _HTML_TAG_LINE.match(line) or _TABLE_ROW.match(line):
            flush()
            if _TABLE_ROW.match(line):
                blocks.append(("table", "", ""))
            continue
        handles = _FIRST_CONTRIBUTION.findall(line)
        if handles:
            flush()
            contributors += [h for h in handles if h not in contributors]
            continue
        heading = _HEADING.match(line)
        if heading:
            flush()
            title = clean_inline(heading.group(2))
            name = title.lower().replace("’", "'")
            is_title = len(heading.group(1)) == 1 and not blocks
            if not (is_title or name in _QUIET_HEADINGS or "contributor" in name):
                blocks.append(("head", "", title))
            continue
        bullet = _BULLET.match(line)
        if bullet:
            flush()
            item.append(bullet.group(1))
            continue
        (item if item else para).append(line.strip())
    flush()
    return blocks, contributors


def is_security(block: tuple) -> bool:
    """Whether a block is a security item, which always leads its section."""
    return block[0] in ("item", "para") and bool(
        _SECURITY.match(f"{block[1]} {block[2]}".strip()))


def label_security(blocks: list) -> list:
    """Label the items under a "Security" heading, so they count as security items."""
    labelled, inside = [], False
    for kind, label, body in blocks:
        if kind == "head":
            inside = bool(_SECURITY_SECTION.match(body))
        elif inside and kind != "table" and not is_security((kind, label, body)):
            label = f"Security: {label}".strip()
        labelled.append((kind, label, body))
    return labelled


def email_blocks(blocks: list) -> tuple[list, bool]:
    """The blocks fit for the email, in its order, and whether any were left out.

    Security items come first, then the sections about new things, then the
    rest in the order of the notes. Text about wrong or missing output stays
    in the full release notes.
    """
    sections, left_out = [("", [])], False
    for block in label_security(blocks):
        if block[0] == "table":
            left_out = True
        elif block[0] == "head":
            sections.append((block[2], []))
        else:
            sections[-1][1].append(block)
    security, new, rest = [], [], []  # new and rest hold (heading, items)
    for title, content in sections:
        security += [(kind, label, _BEFORE_CLAUSE.sub(".", body))
                     for kind, label, body in content if is_security((kind, label, body))]
        others = [b for b in content if not is_security(b)]
        if _SKIPPED_SECTION.search(title):
            left_out = left_out or bool(others)
            continue
        kept, previous_out = [], False
        for kind, label, body in others:
            trimmed = _BEFORE_CLAUSE.sub(".", body)
            text = f"{label} {trimmed}".strip()
            previous_out = bool(_OUTPUT_PROBLEM.search(text)) or (
                previous_out and bool(_LEANS_ON_PREVIOUS.match(text)))
            if previous_out:
                left_out = True
            else:
                kept.append((kind, label, trimmed))
        if not kept:
            continue
        # The heading can describe items that are not in the email.
        heading = "" if _OUTPUT_PROBLEM.search(title) else title
        (new if re.match(r"new\b", title, re.IGNORECASE) else rest).append((heading, kept))
    ordered, under = list(security), ""
    for heading, kept in new + rest:
        # Without a heading of its own, a section would read as part of the one above.
        heading = heading or (_PLAIN_HEADING if under else "")
        if heading and heading != under:
            ordered.append(("head", "", heading))
            under = heading
        ordered += kept
    return ordered, left_out


def select_blocks(blocks: list, current: bool) -> tuple[list, bool]:
    """The blocks one tool's section shows, and whether any were left out.

    A current-versions section shows only the first item or paragraph,
    shortened. A release section shows blocks in order and stops at a block
    boundary once SECTION_MAX_ITEMS items or about SECTION_MAX_CHARS
    characters are in.
    """
    if current:
        content = [b for b in blocks if b[0] != "head"]
        if not content:
            return [], False
        kind, label, body = content[0]
        short = shorten(body, max(CURRENT_NOTES_MAX_CHARS - len(label), 40))
        return [(kind, label, short)], short != body or len(content) > 1
    chosen, items, used, cut = [], 0, 0, False
    for kind, label, body in blocks:
        size = len(label) + len(body)
        if (kind == "item" and items == SECTION_MAX_ITEMS) or (
                chosen and used + size > SECTION_MAX_CHARS):
            cut = True
            break
        if size > SECTION_MAX_CHARS:
            body, cut = shorten(body, SECTION_MAX_CHARS - len(label)), True
        chosen.append((kind, label, body))
        used += size
        items += 1 if kind == "item" else 0
        if cut:
            break
    while chosen and chosen[-1][0] == "head":
        chosen.pop()
    return chosen, cut


def welcome_line(handles: list) -> str:
    """Credit line for first-time contributors, handles as the notes give them."""
    names = [f"@{h}" for h in handles]
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    plural = "s" if len(names) > 1 else ""
    return f"A warm welcome to our first-time contributor{plural} {who}!"


def render_notes(markdown: str, current: bool, notes_url: str = "") -> tuple[str, str]:
    """One tool's release notes as (html, text) for its section of the email."""
    blocks, contributors = notes_blocks(markdown)
    blocks, left_out = email_blocks(blocks)
    chosen, cut = select_blocks(blocks, current)
    cut = cut or left_out
    html_parts, text_parts, list_html, list_text = [], [], [], []

    def close_list():
        if list_html:
            html_parts.append(
                f'<ul style="margin:0 0 18px; padding:0 0 0 20px; font-family:{SANS}; font-size:15px; '
                f'line-height:1.6; color:{SOFT};">' + "".join(list_html) + "</ul>")
            text_parts.append("\n".join(list_text))
            list_html.clear()
            list_text.clear()

    for kind, label, body in chosen:
        if kind == "item":
            lead = (f'<strong style="color:{INK};">{html.escape(label)}</strong> '
                    if label else "")
            list_html.append(
                f'<li style="margin:0 0 8px;">{lead}{html.escape(body)}</li>')
            list_text.append("- " + " ".join(part for part in (label, body) if part))
            continue
        close_list()
        style = (f"margin:4px 0 8px; font-family:{MONO}; font-size:12px; letter-spacing:1px; "
                 f"text-transform:uppercase; color:{MUTED};"
                 if kind == "head" else
                 f"margin:0 0 14px; font-family:{SANS}; font-size:15px; line-height:1.6; color:{SOFT};")
        html_parts.append(f'<p style="{style}">{html.escape(body)}</p>')
        text_parts.append(body)
    close_list()

    extras = []
    if cut and (not current or not chosen):
        line = "Plus more in the full release notes." if chosen else "See the full release notes."
        linked, plain = html.escape(line), line
        if notes_url:
            linked = linked.replace(
                "full release notes",
                f'<a href="{html.escape(notes_url)}" style="color:{INK};">full release notes</a>')
            plain = f"{line[:-1]}: {notes_url}"
        extras.append((linked, plain))
    if not current and contributors:
        line = welcome_line(contributors)
        extras.append((html.escape(line), line))
    for linked, plain in extras:
        html_parts.append(f'<p style="margin:0 0 16px; font-family:{SANS}; font-size:14px; line-height:1.6; '
                          f'color:{MUTED};">{linked}</p>')
        text_parts.append(plain)
    return "\n        ".join(html_parts), "\n\n".join(text_parts)


FALLBACK_INTRO = (
    "New versions of the LEAPP tools are out. Each one below has its main "
    "changes and a download link."
)
SECURITY_INTRO = " They include a security fix, so please update."

CURRENT_FALLBACK_INTRO = (
    "This is where every LEAPP tool stands right now: the current version of "
    "each one and where to download it."
)

# Style reference for the generated intro: Alexis's own words, sampled from
# abrignoni.blogspot.com announcement posts.
VOICE_SAMPLES = """\
- "Tor Browser investigations usually don't go beyond possible user saved \
bookmarks. Thanks to a find by Loicforensic we can locate Tor Browser \
thumbnails of opened tabs."
- "Have you heard about binary JSON in SQLite? I hadn't. Today I was made \
aware of it by digital forensics examiner and software developer \
extraordinaire Alex Caithness."
- "The need to analyze cars for digital forensic artifacts has grown recently \
as vehicles have smart mobile features by default. From GPS coordinates, \
contact databases, call logs, and even automated driving, the forensic value \
of these items cannot be overstated."
- "If you have ever had a folder full of extractions and needed to run them \
through iLEAPP one at a time, this is for you."
"""


def fallback_intro(releases: list, mode: str) -> str:
    """The static intro, which asks readers to update when there is a security fix."""
    if mode == "current":
        return CURRENT_FALLBACK_INTRO
    secure = any(is_security(b) for r in releases for b in label_security(notes_blocks(r["notes"])[0]))
    return FALLBACK_INTRO + (SECURITY_INTRO if secure else "")


def generate_intro(releases: list, mode: str = "window") -> str:
    """Ask Claude for a short intro in Alexis's voice; None-safe fallback.

    The result lands in a Mailjet DRAFT that is reviewed by a human before
    sending, so a bad generation is editable/deletable, never subscriber-facing.
    Any failure (missing key, missing SDK, API error) falls back to a static
    intro rather than blocking the digest.
    """
    try:
        import anthropic

        cap = CURRENT_NOTES_MAX_CHARS if mode == "current" else NOTES_MAX_CHARS
        notes = "\n\n".join(
            f"### {r['tool']} {r['tag']}: {r['name']}\n"
            f"{notes_excerpt(render_notes(r['notes'], mode == 'current')[1], cap)}"
            for r in releases
        )
        if mode == "current":
            task = (
                "Write the intro paragraph for a mailing list email that lists "
                "the current version of every tool on leapps.org: the LEAPP "
                "suite, its companions, the probes and the device tools. This is "
                "not an announcement of something that just shipped: it is a "
                "snapshot of where the suite stands today, so a reader can "
                "check what they are running against what is current. Say that "
                "it covers every tool. Do not imply all of these are new. Keep "
                "it to 2 to 4 sentences. Return only the paragraph, nothing "
                "else.\n\n"
            )
        else:
            task = (
                "Write the intro paragraph for a mailing list email "
                "announcing these releases. Keep it to 2 or 3 short "
                "sentences: name the tools that shipped and the one or two "
                "changes that matter most to a forensic examiner. Do not "
                "walk through every tool's changes, artifacts or fixes: "
                "each tool gets its own section with those details right "
                "below this paragraph. Return only the paragraph, nothing "
                "else.\n\n"
            )
        client = anthropic.Anthropic()
        response = client.messages.create(
            model="claude-opus-4-8",
            max_tokens=1024,
            system=(
                "You write the opening paragraph for the LEAPPs project mailing "
                "list release announcements, in the voice of Alexis Brignoni: "
                "direct, warm, practical, enthusiastic about open source digital "
                "forensics and the community behind it. Plain sentences, no "
                "corporate fluff, no emoji, no hashtags, no markdown. "
                "Never use em-dashes; use periods, commas, colons or "
                "parentheses instead. Do not open with filler hooks that "
                "delay the news, such as telling the reader to grab a "
                "coffee, to buckle up, or to hold on to their hat. Lead "
                "with what shipped. "
                "Occasionally a rhetorical hook or a light touch of humor. "
                "Credit contributors by name when the release notes name them. "
                "If there is a security fix, say so and ask readers to update. "
                "Never mention wrong, missing or corrected output, or running "
                "a case again.\n\n"
                "Style samples of his writing:\n" + VOICE_SAMPLES
            ),
            messages=[{"role": "user", "content": task + notes}],
        )
        if response.stop_reason in ("refusal", "max_tokens"):
            print(f"warning: intro not used (stop reason {response.stop_reason}); "
                  "using fallback.", file=sys.stderr)
            return fallback_intro(releases, mode)
        intro = next(
            (b.text.strip() for b in response.content if b.type == "text"), "")
        if len(intro) > INTRO_MAX_CHARS:
            print(f"warning: generated intro is {len(intro)} characters, over "
                  f"{INTRO_MAX_CHARS}; using fallback.", file=sys.stderr)
            intro = ""
        if _OUTPUT_PROBLEM.search(re.sub(r"\bsecurity fix(?:es)?\b", "", intro, flags=re.IGNORECASE)):
            print("warning: generated intro mentions an output problem; using fallback.",
                  file=sys.stderr)
            intro = ""
        return intro or fallback_intro(releases, mode)
    except Exception as err:  # noqa: BLE001 — intro is best-effort by design
        print(f"warning: intro generation failed ({err}); using fallback.",
              file=sys.stderr)
        return fallback_intro(releases, mode)


def build_email(releases: list, mode: str = "window") -> tuple[str, str, str]:
    """Return (subject, html_part, text_part) for the digest."""
    current = mode == "current"
    if current:
        # Seven tools would make an unreadable subject line, so name the month
        # instead of listing every version.
        subject = ("Current LEAPPs versions: "
                   f"{datetime.now(timezone.utc):%B %Y}")
        heading = "Current versions"
        text_heading = "Current LEAPPs versions"
    else:
        versions = ", ".join(f"{r['tool']} {r['tag']}" for r in releases)
        subject = (f"New LEAPPs release{'s' if len(releases) > 1 else ''}: "
                   f"{versions}")
        heading = f"New release{'s' if len(releases) > 1 else ''}"
        text_heading = "New LEAPPs releases"
    intro = generate_intro(releases, mode)

    sections_html = []
    sections_text = []
    for r in releases:
        notes_html, notes_text = render_notes(r["notes"], current, r["url"])
        # In current mode a tool may have shipped months ago, so the date is
        # part of the answer rather than noise.
        released = (f'<p style="margin:0 0 14px; font-family:{MONO}; font-size:13px; color:{MUTED};">'
                    f'Released {long_date(r["published"])}</p>' if current else "")
        released_text = f"Released {r['published']:%Y-%m-%d}\n" if current else ""
        link = f"{SITE}/{r['anchor']}"
        sections_html.append(f"""
  <tr><td style="padding:26px 0 30px; border-top:1px solid {INK};">
    {kicker(r["tool"])}
    <h2 style="margin:0 0 12px; font-family:{SERIF}; font-size:28px; font-weight:400; line-height:1.12; letter-spacing:-0.3px; color:{INK};">
      {html.escape(r["name"])}
    </h2>{released}
    {notes_html}
    {button(link, "Download " + r["tool"])}
  </td></tr>""")
        notes_block = f"{notes_text}\n\n" if notes_text else ""
        sections_text.append(
            f"{r['tool']}: {r['name']}\n{released_text}\n{notes_block}"
            f"Download: {link}\n")

    body = f"""
  <tr><td style="padding:30px 0 30px;">
    <h1 style="margin:0 0 14px; font-family:{SERIF}; font-size:40px; font-weight:400; line-height:1.05; letter-spacing:-0.6px; color:{INK};">
      {heading}
    </h1>
    <p style="margin:0; font-family:{SANS}; font-size:17px; line-height:1.55; color:{SOFT};">{html.escape(intro)}</p>
  </td></tr>
  {''.join(sections_html)}"""
    html_part = page(title=subject, preheader=intro, label="Releases", body=body)

    text_part = (
        f"{text_heading}\n\n"
        f"{intro}\n\n"
        + "\n----------------------------------------\n\n".join(sections_text)
        + "\nYou are receiving this because you subscribed to the LEAPPs "
        f"mailing list at {SITE}/mailing\n"
    )
    return subject, html_part, text_part


def main() -> int:
    argv = sys.argv[1:]
    dry_run = "--dry-run" in argv
    mode = "current" if "--current" in argv else "window"
    hours = 36
    if "--hours" in argv:
        hours = int(argv[argv.index("--hours") + 1])

    if mode == "current":
        releases = latest_release_per_tool()
        if not releases:
            print("No published releases found for any tool; nothing to do.")
            return 0
    else:
        releases = recent_releases(hours)
        if not releases:
            print(f"No releases published in the last {hours} hours; "
                  "nothing to do.")
            return 0

    subject, html_part, text_part = build_email(releases, mode)
    label = "current version" if mode == "current" else "release"
    print(f"Found {len(releases)} {label}(s): "
          + ", ".join(f"{r['tool']} {r['tag']}" for r in releases))

    if dry_run:
        print(f"--- DRY RUN ---\nSubject: {subject}\n\n{text_part}")
        return 0

    try:
        key = os.environ["MAILJET_API_KEY"]
        secret = os.environ["MAILJET_API_SECRET"]
        list_id = int(os.environ["MAILJET_LIST_ID"])
        sender_email = os.environ["MAILJET_SENDER_EMAIL"]
        sender_name = os.environ["MAILJET_SENDER_NAME"]
    except KeyError as missing:
        print(f"Missing required environment variable: {missing}", file=sys.stderr)
        return 1

    today = datetime.now(timezone.utc).date().isoformat()
    title_prefix = "Current versions" if mode == "current" else "Release digest"
    draft = mailjet_post(
        "/campaigndraft",
        {
            "Locale": "en_US",
            "Subject": subject,
            "Title": f"{title_prefix}: {today}",
            "Sender": sender_name,
            "SenderName": sender_name,
            "SenderEmail": sender_email,
            "ContactsListID": list_id,
            "EditMode": "html2",
        },
        key,
        secret,
    )
    draft_id = draft["Data"][0]["ID"]
    mailjet_post(
        f"/campaigndraft/{draft_id}/detailcontent",
        {"Html-part": html_part, "Text-part": text_part},
        key,
        secret,
    )
    print(f"Created Mailjet draft {draft_id}.")
    print("Review and send it at https://app.mailjet.com/campaigns (Drafts).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
