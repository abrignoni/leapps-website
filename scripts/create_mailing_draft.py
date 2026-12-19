#!/usr/bin/env python3
"""Create a Mailjet campaign draft announcing newly published blog post(s).

Runs from .github/workflows/blog-mailing-draft.yml when a push to main adds a
new file under blog/posts/. For each new post it creates a campaign DRAFT in
Mailjet addressed to the mailing list — it never sends. Review the draft in
the Mailjet dashboard (Campaigns) and send it from there.

Usage:
    python3 scripts/create_mailing_draft.py [--dry-run] [--subject "..."] blog/posts/<slug>.md ...

--subject overrides the default "New on the LEAPPs Blog: <title>" line. Use it when
announcing an update to a post subscribers were already told about, so the second
email does not arrive wearing the first one's subject.

Environment (all required unless --dry-run):
    MAILJET_API_KEY / MAILJET_API_SECRET   API credentials (repo secrets)
    MAILJET_LIST_ID                        numeric contact list ID
    MAILJET_SENDER_EMAIL                   validated sender address in Mailjet
    MAILJET_SENDER_NAME                    sender display name
"""

from __future__ import annotations

import base64
import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_blog_index import parse_frontmatter  # noqa: E402
from mail_style import (INK, MONO, MUTED, SANS, SERIF, SITE, SOFT, STROKE,  # noqa: E402
                        button, long_date, page, tool_for)

API_BASE = "https://api.mailjet.com/v3/REST"


def mailjet_post(path: str, payload: dict, key: str, secret: str) -> dict:
    token = base64.b64encode(f"{key}:{secret}".encode()).decode()
    request = urllib.request.Request(
        API_BASE + path,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Basic {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        body = err.read().decode(errors="replace")
        print(f"Mailjet API error on {path}: HTTP {err.code}\n{body}", file=sys.stderr)
        raise SystemExit(1) from err


def build_email(meta: dict, slug: str) -> tuple[str, str]:
    """Return (html_part, text_part) for the announcement email."""
    title = html.escape(meta["title"])
    author = html.escape(meta["author"])
    excerpt = html.escape(meta["excerpt"])
    date = meta["date"]
    post_url = f"{SITE}/blog-post?post={slug}"
    card_url = f"{SITE}/blog/og/{slug}.png"

    label = "New on the blog" + (f" · {tool}" if (tool := tool_for(meta.get("tags"))) else "")
    body = f"""
  <tr><td style="padding:26px 0 0;">
    <a href="{post_url}" style="text-decoration:none;">
      <img src="{card_url}" alt="{title}" width="600"
           style="display:block; width:100%; height:auto; border:1px solid {STROKE};" />
    </a>
  </td></tr>
  <tr><td style="padding:28px 0 36px;">
    <h1 style="margin:0 0 14px; font-family:{SERIF}; font-size:36px; font-weight:400; line-height:1.08; letter-spacing:-0.5px;">
      <a href="{post_url}" style="color:{INK}; text-decoration:none;">{title}</a>
    </h1>
    <p style="margin:0 0 20px; font-family:{SANS}; font-size:17px; line-height:1.55; color:{SOFT};">{excerpt}</p>
    <p style="margin:0 0 26px; padding:12px 0 0; border-top:1px solid {INK}; font-family:{MONO}; font-size:13px; line-height:1.5; color:{MUTED};">
      {author} &middot; {html.escape(long_date(date))}
    </p>
    {button(post_url, "Read the post")}
  </td></tr>"""
    html_part = page(title=meta["title"], preheader=meta["excerpt"], label=label, body=body)

    text_part = (
        f"New on the LEAPPs Blog\n"
        f"\n"
        f"{meta['title']}\n"
        f"By {meta['author']} - {date}\n"
        f"\n"
        f"{meta['excerpt']}\n"
        f"\n"
        f"Read the post: {post_url}\n"
        f"\n"
        f"You are receiving this because you subscribed to the LEAPPs mailing "
        f"list at {SITE}/mailing\n"
    )
    return html_part, text_part


def main() -> int:
    argv = sys.argv[1:]
    dry_run = "--dry-run" in argv
    custom_subject = None
    if "--subject" in argv:
        index = argv.index("--subject")
        try:
            custom_subject = argv[index + 1]
        except IndexError:
            print("--subject requires a value", file=sys.stderr)
            return 1
        del argv[index:index + 2]
    args = [a for a in argv if a != "--dry-run"]
    if not args:
        print("No post files given; nothing to do.")
        return 0

    if not dry_run:
        try:
            key = os.environ["MAILJET_API_KEY"]
            secret = os.environ["MAILJET_API_SECRET"]
            list_id = int(os.environ["MAILJET_LIST_ID"])
            sender_email = os.environ["MAILJET_SENDER_EMAIL"]
            sender_name = os.environ["MAILJET_SENDER_NAME"]
        except KeyError as missing:
            print(f"Missing required environment variable: {missing}", file=sys.stderr)
            return 1

    for arg in args:
        path = Path(arg)
        meta = parse_frontmatter(path.read_text(encoding="utf-8-sig"))
        if meta is None or any(k not in meta for k in ("title", "date", "author", "excerpt")):
            print(f"{path.name}: missing or incomplete frontmatter, skipping.", file=sys.stderr)
            continue

        slug = path.stem
        subject = custom_subject or f"New on the LEAPPs Blog: {meta['title']}"
        html_part, text_part = build_email(meta, slug)

        if dry_run:
            print(f"--- DRY RUN: {slug} ---")
            print(f"Subject: {subject}")
            print(text_part)
            continue

        draft = mailjet_post(
            "/campaigndraft",
            {
                "Locale": "en_US",
                "Subject": subject,
                "Title": f"Blog announcement: {slug}",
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
        print(f"Created Mailjet draft {draft_id} for {slug}.")
        print("Review and send it at https://app.mailjet.com/campaigns (Drafts).")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
