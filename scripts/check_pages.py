#!/usr/bin/env python3
"""Check the site's pages against each other and against the files they point at.

There is no page builder here: every page carries its own copy of the menu, the
footer and the stylesheet links, so one page can drift without anyone noticing.
This reads the files only. It makes no network requests, so it says nothing
about links to other sites.

    1. Every link, image and script on this site points at a file that exists,
       and a link to part of a page (#name) names something on that page. Every
       file a stylesheet loads exists too.
    2. The menu and the footer are the same on every page.
    3. Every page asks for the same version of each shared stylesheet and script.
    4. Every icon a page uses is in css/icons.css.
    5. Nothing from another site is loaded as "latest": it must name a version.
    6. No page repeats an id, leaves an image without alt text, or has other
       than one h1.
    7. The questions repeated on the homepage have the same answers as in Docs.
    8. Releases lists every tool on Probes and Device tools, with the same line.

Usage:
    python3 scripts/check_pages.py
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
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


class Page(HTMLParser):
    """What the checks need from one page. Text inside scripts and styles is not markup."""

    def __init__(self, source: str):
        super().__init__()
        self.links: list = []
        self.ids: list = []
        self.no_alt: list = []
        self.h1 = 0
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        self.links += [values[k].strip() for k in ("href", "src", "poster") if values.get(k)]
        if values.get("id"):
            self.ids.append(values["id"])
        if tag == "img" and "alt" not in values:
            self.no_alt.append(values.get("src", ""))
        if tag == "h1":
            self.h1 += 1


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


def check_links(name: str, links: list, ids: dict, errors: list) -> None:
    for link in links:
        parts = urlsplit(link)
        if parts.scheme not in ("", "http", "https"):
            continue
        if parts.netloc and parts.netloc != SITE_HOST:
            continue
        if not parts.path and not parts.netloc:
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
    block = re.sub(r' aria-current="[^"]*"', "", found.group(0))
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


class ToolLines(HTMLParser):
    """The tools a page describes, and the rows of the tool lists on Releases.

    tools: (section id, the line under the tool's name) for each tool section.
    rows:  (link, line) for each row of a tool list.
    """

    def __init__(self, source: str):
        super().__init__()
        self.tools: list = []
        self.rows: list = []
        self.tool = None  # the tool section being read, if this is one
        self.open_lists = 0
        self.reading = None  # (tag, the entry its text belongs to)
        self.feed(source)
        self.close()
        self.tools = [(name, " ".join(line.split())) for name, line in self.tools]
        self.rows = [(link, " ".join(line.split())) for link, line in self.rows]

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = (values.get("class") or "").split()
        name = values.get("id") or ""
        if tag == "section":
            self.tool = None
            if "lp-tool-section" in classes and name.startswith("section-"):
                self.tool = [name, ""]
                self.tools.append(self.tool)
        elif "lp-tool-fullname" in classes and self.tool:
            self.reading = (tag, self.tool)
        elif tag == "ul" and "lp-tool-list" in classes:
            self.open_lists += 1
        elif tag == "a" and self.open_lists:
            self.rows.append([values.get("href") or "", ""])
        elif tag == "span" and self.open_lists and self.rows:
            self.reading = (tag, self.rows[-1])

    def handle_endtag(self, tag):
        if self.reading and tag == self.reading[0]:
            self.reading = None
        elif tag == "ul" and self.open_lists:
            self.open_lists -= 1

    def handle_data(self, data):
        if self.reading:
            self.reading[1][1] += data


def check_tool_lists(all_pages: dict, errors: list) -> None:
    rows = ToolLines(all_pages.get("releases.html", "")).rows
    listed = dict(rows)
    links = [link for link, _ in rows]
    for link in sorted({link for link in links if links.count(link) > 1}):
        errors.append(f"releases.html: {link} is in the tool lists more than once")
    for page in ("probes", "device-tools"):
        tools = ToolLines(all_pages.get(f"{page}.html", "")).tools
        if not tools:
            errors.append(f"{page}.html: found no tools to compare with releases.html")
        for section, line in tools:
            link = f"/{page}#{section}"
            if not line:
                errors.append(f"{page}.html: {section} has no line under its name")
            elif link not in listed:
                errors.append(f"releases.html: {link} is not in the tool lists")
            elif listed[link] != line:
                errors.append(f"releases.html: the line for {link} is not the one in {page}.html")


def check(all_pages: dict) -> list:
    errors: list = []
    parsed = {name: Page(source) for name, source in all_pages.items()}
    ids = {name: set(page.ids) for name, page in parsed.items()}

    for name, page in parsed.items():
        check_links(name, page.links, ids, errors)
        for value in sorted({i for i in page.ids if page.ids.count(i) > 1}):
            errors.append(f"{name}: id {value!r} is used more than once")
        for src in page.no_alt:
            errors.append(f"{name}: image without alt text: {src}")
        # A page whose script writes the heading has none in its markup.
        if page.h1 != 1 and (page.h1 or "<h1" not in all_pages[name]):
            errors.append(f"{name}: has {page.h1} h1 headings, should have 1")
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
    icon_rules = icon_css.read_text(encoding="utf-8") if icon_css.is_file() else ""
    defined = set(re.findall(r"\.ti-([a-z0-9-]+):before", icon_rules))
    for name in sorted(icons_used() - defined):
        errors.append(f"css/icons.css: no icon {name!r}. Run tools/icons/build.py")
    for name, source in all_pages.items():
        if re.search(r'class="[^"]*\bti ti-', source) and "/css/icons.css" not in source:
            errors.append(f"{name}: uses icons but does not load css/icons.css")

    for style in sorted((ROOT / "css").glob("*.css")):
        rules = re.sub(r"/\*.*?\*/", "", style.read_text(encoding="utf-8"), flags=re.S)
        for quoted, bare in re.findall(r"url\(\s*(?:[\"']([^\"']*)|([^\"')\s]+))", rules):
            parts = urlsplit(quoted or bare)
            if parts.scheme or parts.netloc or not parts.path:
                continue
            base = ROOT if parts.path.startswith("/") else style.parent
            if not (base / unquote(parts.path).lstrip("/")).is_file():
                errors.append(f"css/{style.name}: {parts.path} does not exist")

    check_tool_lists(all_pages, errors)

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
