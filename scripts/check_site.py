"""Check the static pages that GitHub Pages serves from the repo root.

Fails if a page has a local link, script, stylesheet or image that points at a
file which is not in the repo. External URLs are not fetched; CI should not
depend on other people's servers being up.
"""

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ATTRS = {"a": "href", "link": "href", "script": "src", "img": "src", "source": "src"}


class RefCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        wanted = ATTRS.get(tag)
        if not wanted:
            return
        for name, value in attrs:
            if name == wanted and value:
                self.refs.append((self.getpos()[0], value))


def is_local(ref: str) -> bool:
    parsed = urlparse(ref)
    if parsed.scheme or parsed.netloc:
        return False
    return not ref.startswith(("#", "mailto:", "tel:", "javascript:", "data:"))


def resolve(page: Path, ref: str) -> Path:
    path = urlparse(ref).path
    target = ROOT / path.lstrip("/") if path.startswith("/") else page.parent / path
    if target.is_dir() or path.endswith("/"):
        target = target / "index.html"
    return target


def main() -> int:
    pages = sorted(ROOT.glob("*.html"))
    if not pages:
        print("no html pages found at the repo root")
        return 1
    problems = []
    for page in pages:
        collector = RefCollector()
        collector.feed(page.read_text(encoding="utf-8"))
        for line, ref in collector.refs:
            if is_local(ref) and not resolve(page, ref).exists():
                problems.append(f"{page.name}:{line}: missing {ref}")
    for p in problems:
        print(p)
    print(f"checked {len(pages)} pages, {len(problems)} broken local references")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
