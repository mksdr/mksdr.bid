"""Regression tests for the strict byte limit and resource graph."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from check_site import LIMIT, Site

ORIGIN = "https://mksdr.bid/"


class ResourceCheckTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())

    def inspect(self, page="index.html"):
        return Site(self.root, ORIGIN).inspect(page)

    def test_strict_byte_limit_and_exit_status(self):
        program = Path(__file__).with_name("check_site.py")
        html = b"<!doctype html><title>Boundary</title>"
        for byte_count, status in ((LIMIT - 1, 0), (LIMIT, 1)):
            with self.subTest(byte_count=byte_count):
                self.put("index.html", html + b" " * (byte_count - len(html)))
                result = subprocess.run([sys.executable, str(program), str(self.root)], capture_output=True)
                self.assertEqual(result.returncode, status, result.stderr.decode())
                self.assertIn(b"PASS" if status == 0 else b"FAIL", result.stdout)

    def test_recursive_css_assets_and_icon_roles(self):
        self.put("index.html", '''
<link rel="stylesheet" href="/css/main.css">
<link rel="apple-touch-icon" href="/icon.png">
<link rel="icon" href="/icon.svg">
<img src="photo.jpg" srcset="data:image/gif;base64,R0lG 1x, wide.jpg 2x" alt="">
<img src="icon.png" alt=""><img src="body.svg" alt="">
<a href="attachment.pdf" download>Download</a><a href="https://example.test/">External</a>
''')
        self.put("css/main.css", r'''
/* background: url(https://example.test/ignore); */
@import "nested.css";
.test { background-image: image-set("tile.webp" 1x, url("tile2.webp") 2x); }
.test::after { content: "url(https://example.test/ignore)"; }
''')
        self.put("css/nested.css", r'''
@import url(main.css);
@font-face { src: u\72l(../local.woff2); }
@media (width < 50rem) { .test { mask: url(../body.svg#shape); } }
''')
        self.put("icon.svg", '<svg><path id="mark"/></svg>')
        self.put("body.svg", '<svg><path id="shape"/></svg>')
        for name in ("icon.png", "photo.jpg", "wide.jpg", "css/tile.webp", "css/tile2.webp", "attachment.pdf", "local.woff2"):
            self.put(name, b"file")
        sizes, excluded, errors = self.inspect()
        self.assertEqual(errors, [])
        self.assertEqual(set(sizes), {
            "index.html", "css/main.css", "css/nested.css", "icon.png", "icon.svg", "local.woff2",
        })
        self.assertEqual(excluded, {"photo.jpg", "wide.jpg", "body.svg", "css/tile.webp", "css/tile2.webp"})

    def test_external_images_and_embedded_svg_dependencies_fail(self):
        self.put("index.html", '<img src="/body.svg" alt=""><img src="//example.test/photo.jpg" alt="">')
        self.put("body.svg", '<svg><image href="https://example.test/inside.png"/></svg>')
        _, _, errors = self.inspect()
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("inside.png" in error for error in errors))

    def test_internal_paths_fragments_and_redirects(self):
        self.put("index.html", '<a href="/post/#content">Post</a><a href="/post/#absent">Broken</a>')
        self.put("post/index.html", '<main id="content"><img src="missing.png" alt=""></main>')
        self.put("alias/index.html", '<meta http-equiv="refresh" content="0;url=/post/">')
        sizes, _, errors = self.inspect()
        self.assertEqual(set(sizes), {"index.html"})
        self.assertEqual(len(errors), 1)
        self.assertIn("absent", errors[0])
        sizes, _, errors = self.inspect("alias/index.html")
        self.assertIn("post/index.html", sizes)
        self.assertIn("missing.png", errors[0])

    def test_icon_manifest_and_feed_discovery(self):
        self.put("index.html", '''
<link rel="manifest" href="site.webmanifest">
<link rel="alternate" type="application/atom+xml" href="atom.xml">
<link rel="canonical" href="https://mksdr.bid/">
''')
        self.put("site.webmanifest", '{"icons":[{"src":"icon.png"}],"start_url":"/"}')
        self.put("icon.png", b"icon")
        self.put("atom.xml", b"<feed/>")
        sizes, _, errors = self.inspect()
        self.assertEqual(errors, [])
        self.assertEqual(set(sizes), {"index.html", "site.webmanifest", "icon.png", "atom.xml"})


if __name__ == "__main__":
    unittest.main()
