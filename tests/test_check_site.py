"""Tests for scripts/check_site.py. Run with: python -m unittest discover tests"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_site  # noqa: E402


class IsLocalTest(unittest.TestCase):
    def test_external_and_special_refs_are_not_local(self):
        for ref in ("https://example.com/a.css", "//cdn.example.com/x.js",
                    "#top", "mailto:a@b.com", "tel:123", "javascript:void(0)",
                    "data:image/png;base64,AAAA"):
            self.assertFalse(check_site.is_local(ref), ref)

    def test_relative_and_root_refs_are_local(self):
        for ref in ("finops.html", "assets/site.css", "/assets/site.css", "../x.png"):
            self.assertTrue(check_site.is_local(ref), ref)


class ResolveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.old_root = check_site.ROOT
        check_site.ROOT = self.root
        self.addCleanup(setattr, check_site, "ROOT", self.old_root)

    def test_relative_ref_resolves_next_to_page(self):
        page = self.root / "index.html"
        self.assertEqual(check_site.resolve(page, "a.html"), self.root / "a.html")

    def test_root_ref_resolves_from_repo_root(self):
        page = self.root / "sub" / "p.html"
        self.assertEqual(check_site.resolve(page, "/assets/x.css"), self.root / "assets" / "x.css")

    def test_trailing_slash_means_index_html(self):
        page = self.root / "index.html"
        self.assertEqual(check_site.resolve(page, "docs/"), self.root / "docs" / "index.html")

    def test_query_and_fragment_are_ignored(self):
        page = self.root / "index.html"
        self.assertEqual(check_site.resolve(page, "a.html?x=1#top"), self.root / "a.html")


class MainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.old_root = check_site.ROOT
        check_site.ROOT = self.root
        self.addCleanup(setattr, check_site, "ROOT", self.old_root)

    def test_no_pages_fails(self):
        self.assertEqual(check_site.main(), 1)

    def test_valid_links_pass(self):
        (self.root / "other.html").write_text("<p>hi</p>")
        (self.root / "index.html").write_text(
            '<a href="other.html">x</a><a href="https://example.com">y</a><a href="#top">z</a>'
        )
        self.assertEqual(check_site.main(), 0)

    def test_missing_local_asset_fails(self):
        (self.root / "index.html").write_text('<img src="assets/missing.png">')
        self.assertEqual(check_site.main(), 1)

    def test_missing_stylesheet_and_script_fail(self):
        (self.root / "index.html").write_text(
            '<link rel="stylesheet" href="nope.css"><script src="nope.js"></script>'
        )
        collector = check_site.RefCollector()
        collector.feed((self.root / "index.html").read_text())
        self.assertEqual([r for _, r in collector.refs], ["nope.css", "nope.js"])
        self.assertEqual(check_site.main(), 1)

    def test_id_lookup_with_matching_element_passes(self):
        (self.root / "index.html").write_text(
            '<span id="footer-year">2026</span>'
            "<script>document.getElementById('footer-year').textContent = 1;</script>"
        )
        self.assertEqual(check_site.main(), 0)

    def test_id_lookup_without_element_fails(self):
        # e.g. the year script kept after the span it fills was deleted
        (self.root / "index.html").write_text(
            '<span class="footer-copy">2026</span>'
            '<script>document.getElementById("footer-year").textContent = 1;</script>'
        )
        self.assertEqual(check_site.main(), 1)

    def test_id_must_be_on_the_same_page(self):
        (self.root / "a.html").write_text('<div id="hero-pin"></div>')
        (self.root / "b.html").write_text("<script>getElementById('hero-pin')</script>")
        self.assertEqual(check_site.main(), 1)


if __name__ == "__main__":
    unittest.main()
