#!/usr/bin/env python3
"""Check the built MkDocs site against the original Markdown sources.

Run it after render_docs.py and ``mkdocs build``, with a copy of the unrendered sources
(render_docs.py edits the docs in place):

    python3 .github/check_docs.py --src <original-docs> --site site --extra README.md

Checks:
  * The list structure of each page matches what GitHub renders,
    so no nested list gets flattened by python-markdown.
  * Every fenced code block of a page is rendered as a code block.
  * No text line directly follows a list item without a blank line,
    which would merge it into that list item (on GitHub and in MkDocs).

Findings are printed as GitHub annotations and the script exits with 1 if there are any.
"""

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from markdown_it import MarkdownIt

FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
LIST_ITEM_RE = re.compile(r"^\s*([-*+]|\d+\.)\s")
QUOTE_RE = re.compile(r"^\s*>\s?")
CONTINUATION_EXCEPTIONS_RE = re.compile(r"^(#|\||\[!)")


def source_structure(text: str) -> tuple[list[tuple[int, int]], int]:
    """Return ``(depth, line)`` of every list item and the number of code blocks."""
    depth = 0
    items: list[tuple[int, int]] = []
    code_blocks = 0
    for tok in MarkdownIt("commonmark").parse(text):
        if tok.type in ("bullet_list_open", "ordered_list_open"):
            depth += 1
        elif tok.type in ("bullet_list_close", "ordered_list_close"):
            depth -= 1
        elif tok.type == "list_item_open":
            items.append((depth, tok.map[0] + 1 if tok.map else 0))
        elif tok.type == "fence":
            code_blocks += 1
    return items, code_blocks


class SiteParser(HTMLParser):
    """Collect the list item depths and code blocks of the page content (``<article>``)."""

    def __init__(self) -> None:
        super().__init__()
        self.in_article = False
        self.depth = 0
        self.list_depths: list[int] = []
        self.code_blocks = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "article" and "md-content__inner" in (dict(attrs).get("class") or ""):
            self.in_article = True
        if not self.in_article:
            return
        if tag in ("ul", "ol"):
            self.depth += 1
        elif tag == "li":
            self.list_depths.append(self.depth)
        elif tag == "pre":
            self.code_blocks += 1

    def handle_endtag(self, tag: str) -> None:
        if not self.in_article:
            return
        if tag in ("ul", "ol"):
            self.depth -= 1
        elif tag == "article":
            self.in_article = False


def merged_lines(text: str) -> list[int]:
    """Return the line numbers of text lines that directly follow a list item."""
    found: list[int] = []
    in_code = False
    in_list = False
    for number, raw in enumerate(text.split("\n"), 1):
        line = QUOTE_RE.sub("", raw, count=1) if QUOTE_RE.match(raw) else raw
        if FENCE_RE.match(line):
            in_code = not in_code
            continue
        if in_code:
            continue
        if not line.strip():
            in_list = False
            continue
        if LIST_ITEM_RE.match(line):
            in_list = True
            continue
        if in_list and line.startswith(" "):
            continue
        if in_list and not CONTINUATION_EXCEPTIONS_RE.match(line):
            found.append(number)
        in_list = False
    return found


def site_page(site: Path, rel: Path) -> Path:
    """Map a source page (relative to the docs dir) to its built HTML file."""
    if rel.stem == "index":
        return site / rel.parent / "index.html"
    return site / rel.with_suffix("") / "index.html"


def error(file: str, line: int, message: str) -> None:
    print(f"::error file={file},line={line}::{message}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--src", required=True, help="Directory with the original (unrendered) Markdown docs")
    parser.add_argument("--site", default="site", help="Built MkDocs site directory")
    parser.add_argument("--docs-path", default="docs", help="Path of the docs directory in the repository (for messages)")
    parser.add_argument("--extra", nargs="*", default=[], help="Additional Markdown files to check for merged lines")
    args = parser.parse_args()

    src, site = Path(args.src), Path(args.site)
    errors = 0
    pages = sorted(src.rglob("*.md"))
    for path in pages:
        rel = path.relative_to(src)
        shown = f"{args.docs_path}/{rel.as_posix()}"
        text = path.read_text(encoding="utf-8")

        for line in merged_lines(text):
            error(shown, line, "Text directly after a list item is merged into it, add a blank line before it")
            errors += 1

        html = site_page(site, rel)
        if not html.is_file():
            error(shown, 1, f"Built page not found: {html}")
            errors += 1
            continue
        page = SiteParser()
        page.feed(html.read_text(encoding="utf-8"))
        items, code_blocks = source_structure(text)

        depths = [depth for depth, _ in items]
        if depths != page.list_depths:
            line = next(
                (ln for (d, ln), h in zip(items, page.list_depths) if d != h),
                items[min(len(items), len(page.list_depths))][1] if len(items) > len(page.list_depths) else 1,
            )
            error(shown, line, "List nesting in MkDocs differs from GitHub (check the indentation of this list)")
            errors += 1
        if code_blocks != page.code_blocks:
            error(shown, 1, f"{code_blocks} code blocks in the source, but {page.code_blocks} in the built page")
            errors += 1

    for extra in args.extra:
        for line in merged_lines(Path(extra).read_text(encoding="utf-8")):
            error(extra, line, "Text directly after a list item is merged into it, add a blank line before it")
            errors += 1

    print(f"Checked {len(pages)} pages and {len(args.extra)} extra files: {errors} problem(s) found.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
