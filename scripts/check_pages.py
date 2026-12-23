#!/usr/bin/env python3
"""Check the site's pages against each other and against the files they point at.

There is no page builder here: every page carries its own copy of the menu, the
footer and the stylesheet links, so one page can drift without anyone noticing.
This reads the files only. It makes no network requests, so it says nothing
about links to other sites.

    1. Every link, image and script on this site points at a file that exists,
       and a link to part of a page (#name) names something on that page.
    2. The menu and the footer are the same on every page.
    3. Every page asks for the same version of each shared stylesheet and script.
    4. Every icon a page uses is in css/icons.css.
    5. Nothing from another site is loaded as "latest": it must name a version.
    6. No page repeats an id, leaves an image without alt text, or has other
       than one h1.
    7. The questions repeated on the homepage have the same answers as in Docs.

Usage:
    python3 scripts/check_pages.py
"""

from __future__ import annotations

import html
import re
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE_HOST = "leapps.org"

ICON_RE = re.compile(r"(?<![\w-])ti-([a-z0-9]+(?:-[a-z0-9]+)*)")
SHARED_RE = re.compile(r"/((?:css/|js/)[\w-]+\.(?:css|js)|analytics\.js)(?:\?v=(\d+))?[\"']")


def pages() -> dict:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(ROOT.glob("*.html"))}


def icons_used() -> set:
    """Icon names in the pages and shared scripts, including ones a script writes in."""
    sources = [*ROOT.glob("*.html"), *(ROOT / "js").glob("*.js")]
    return {name for p in sources for name in ICON_RE.findall(p.read_text(encoding="utf-8"))}


def markup(source: str) -> str:
    """The page without comments, styles and scripts, whose text only looks like markup."""
    source = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    return re.sub(r"(<(script|style)\b[^>]*>).*?</\2>", r"\1", source, flags=re.S)


def target_file(path: str):
    """The file the site serves for a path, or None."""
    path = unquote(path)
    if path == "/":
        return ROOT / "index.html"
    base = ROOT / path.strip("/")
    for candidate in (base, base.with_name(base.name + ".html"), base / "index.html"):
        if candidate.is_file():
            return candidate
    return None


def check_links(name: str, body: str, ids: dict, errors: list) -> None:
    for raw in re.findall(r"\b(?:href|src|poster)=\"([^\"]*)\"", body):
        link = html.unescape(raw).strip()
        parts = urlsplit(link)
        if parts.scheme not in ("", "http", "https") or not link:
            continue
        if parts.netloc and parts.netloc != SITE_HOST:
            continue
        if not parts.path:
            target = ROOT / name
        else:
            if not parts.netloc and not parts.path.startswith("/"):
                # A relative address breaks when the page is served from another depth.
                errors.append(f"{name}: {link!r} should start with a slash")
                continue
            target = target_file(parts.path or "/")
        if target is None:
            errors.append(f"{name}: {link!r} points at nothing")
            continue
        if parts.path and target.name == "blog-post.html":
            slug = parse_qs(parts.query).get("post", [""])[0]
            if not (ROOT / "blog" / "posts" / f"{slug}.md").is_file():
                errors.append(f"{name}: {link!r} names no post")
            continue
        if parts.fragment and target.parent == ROOT and target.name in ids:
            if unquote(parts.fragment) not in ids[target.name]:
                errors.append(f"{name}: {link!r}, but {target.name} has no such section")


def shared_block(source: str, pattern: str) -> str:
    found = re.search(pattern, source, re.S)
    if not found:
        return ""
    block = re.sub(r' (?:aria-current="[^"]*"|class="here")', "", found.group(0))
    return block.replace('href="#', 'href="/#')


def check_same(kind: str, by_page: dict, errors: list) -> None:
    """Report the pages that differ from what most pages have."""
    groups = defaultdict(list)
    for name, value in by_page.items():
        groups[value].append(name)
    if len(groups) > 1:
        usual = max(groups.values(), key=len)
        for value, names in groups.items():
            if names is not usual:
                what = "has no" if not value else "has a different"
                errors.append(f"{', '.join(names)}: {what} {kind} (compare {usual[0]})")


def questions(source: str) -> dict:
    pairs = re.findall(
        r'<details class="faq-item"><summary>(.*?)</summary><div class="faq-answer">(.*?)</div></details>',
        source, re.S)
    return dict(pairs)


def check(all_pages: dict) -> list:
    errors: list = []
    bodies = {name: markup(source) for name, source in all_pages.items()}
    id_lists = {name: re.findall(r'\sid="([^"]+)"', body) for name, body in bodies.items()}
    ids = {name: set(found) for name, found in id_lists.items()}

    for name, body in bodies.items():
        check_links(name, body, ids, errors)
        for value in sorted({i for i in id_lists[name] if id_lists[name].count(i) > 1}):
            errors.append(f"{name}: id {value!r} is used more than once")
        for tag in re.findall(r"<img\b[^>]*>", body):
            if not re.search(r"\salt=", tag):
                errors.append(f"{name}: image without alt text: {tag[:90]}")
        count = len(re.findall(r"<h1\b", body))
        if not count and "<h1" in all_pages[name]:
            count = 1  # the page's script writes the heading
        if count != 1:
            errors.append(f"{name}: has {count} h1 headings, should have 1")
        for loose in re.findall(r"https://[^\"'\s]*@latest[^\"'\s]*", all_pages[name]):
            errors.append(f"{name}: {loose} has no fixed version")

    check_same("menu", {n: shared_block(s, r'<nav id="mainnav".*?</nav>') for n, s in all_pages.items()}, errors)
    check_same("footer", {n: shared_block(s, r'<footer class="foot">.*?</footer>') for n, s in all_pages.items()}, errors)

    versions = defaultdict(lambda: defaultdict(list))
    for name, source in all_pages.items():
        for path, version in SHARED_RE.findall(source):
            versions[path][version].append(name)
    for path, found in versions.items():
        if len(found) > 1:
            detail = "; ".join(f"v={v or 'none'} on {', '.join(sorted(set(n)))}" for v, n in sorted(found.items()))
            errors.append(f"{path}: pages ask for different versions: {detail}")

    icon_css = ROOT / "css" / "icons.css"
    defined = set(re.findall(r"\.ti-([a-z0-9-]+):before", icon_css.read_text(encoding="utf-8"))) if icon_css.is_file() else set()
    for name in sorted(icons_used() - defined):
        errors.append(f"css/icons.css: no icon {name!r}. Run tools/icons/build.py")
    for name, source in all_pages.items():
        if re.search(r'class="[^"]*\bti ti-', source) and "/css/icons.css" not in source:
            errors.append(f"{name}: uses icons but does not load css/icons.css")

    full = questions(all_pages.get("docs.html", ""))
    for question, answer in questions(all_pages.get("index.html", "")).items():
        if full.get(question) != answer:
            errors.append(f"index.html: the answer to {question!r} is not the one in docs.html")
    return errors


def main() -> int:
    all_pages = pages()
    errors = check(all_pages)
    if errors:
        print("Page problems:\n")
        for error in errors:
            print(f"  {error}")
        print()
        return 1
    print(f"{len(all_pages)} pages checked, no problems.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
