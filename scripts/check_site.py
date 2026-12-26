"""Check the static pages that GitHub Pages serves from the repo root.

Fails if a page has a local link, script, stylesheet or image that points at a
file which is not in the repo, or if its inline script looks up an element id
with getElementById that the page does not have (the script would then throw
and stop drawing everything after that line). External URLs are not fetched; CI should not
depend on other people's servers being up.
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ID_LOOKUP = re.compile(r"""getElementById\(\s*['"]([^'"]+)['"]\s*\)""")
ATTRS = {"a": "href", "link": "href", "script": "src", "img": "src", "source": "src"}


class RefCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id" and value:
                self.ids.add(value)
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
        text = page.read_text(encoding="utf-8")
        collector.feed(text)
        for line, ref in collector.refs:
            if is_local(ref) and not resolve(page, ref).exists():
                problems.append(f"{page.name}:{line}: missing {ref}")
        for match in ID_LOOKUP.finditer(text):
            if match.group(1) not in collector.ids:
                line = text.count("\n", 0, match.start()) + 1
                problems.append(f"{page.name}:{line}: no element with id {match.group(1)}")
    for p in problems:
        print(p)
    print(f"checked {len(pages)} pages, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
