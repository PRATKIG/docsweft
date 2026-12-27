import tempfile
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from crawlquill import convert

from docsweft import Page, crawl, llms_txt, parse, write
from docsweft.build import section_of, summary, twin_path
from docsweft.crawl import normalise

SITE = Path(__file__).parent.parent / "examples" / "site"


class Quiet(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/robots.txt":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"User-agent: *\nDisallow: /pricing.html")
        else:
            super().do_GET()

    def log_message(self, *args):
        pass


def page(url, html):
    return Page(url, convert(f"<body><main>{html}</main></body>", url))


class Build(unittest.TestCase):
    def test_twin_paths_follow_the_spec(self):
        for url, expected in {
            "https://a.io": "/index.html.md",
            "https://a.io/docs/": "/docs/index.html.md",
            "https://a.io/x.html": "/x.html.md",
            "https://a.io/about": "/about.md",
        }.items():
            self.assertEqual(twin_path(url), expected)

    def test_index_html_is_the_folder(self):
        self.assertEqual(normalise("https://A.io/docs/index.html?x=1#y"), "https://a.io/docs/")

    def test_sections(self):
        self.assertEqual(section_of("https://a.io/getting-started/x"), "Getting started")
        self.assertEqual(section_of("https://a.io/pricing"), "Pages")
        self.assertEqual(section_of("https://a.io/privacy.html"), "Optional")

    def test_summary_falls_back_to_the_first_sentence(self):
        item = page("https://a.io/x", "<h1>T</h1><p>See <a href='/y'>the <b>guide</b></a> first. Then more.</p>")
        self.assertEqual(summary(item), "See the guide first.")

    def test_long_summary_is_cut_at_a_word(self):
        text = summary(page("https://a.io/x", f"<p>{'word ' * 80}</p>"))
        self.assertTrue(text.endswith("word...") and len(text) <= 163)

    def test_crafted_url_cannot_escape_the_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "out"
            write([page("https://a.io/", "<p>Hi</p>"), page("https://a.io/%2e%2e/%2e%2e/evil", "<p>x</p>")], target)
            self.assertEqual([p.name for p in Path(folder).iterdir()], ["out"])

    def test_no_pages_is_an_error(self):
        with self.assertRaises(ValueError):
            llms_txt([])


class Check(unittest.TestCase):
    def test_reports_problems_with_line_numbers(self):
        problems = parse("# A\n\n## Docs\n- [x](/x)\n- broken\n- [y](/x)\n").problems
        self.assertEqual(len(problems), 3)
        self.assertIn("line 5", problems[0])
        self.assertIn("already listed on line 4", problems[1])

    def test_empty_file(self):
        self.assertEqual(parse("").problems[0], "missing H1 title")


class EndToEnd(unittest.TestCase):
    def test_crawl_build_and_check(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(SITE)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        notes = []
        try:
            pages = crawl(f"http://127.0.0.1:{server.server_port}", delay=0, log=notes.append)
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(len(pages), 4)
        self.assertIn("robots.txt", notes[0])
        text = llms_txt(pages)
        self.assertEqual(parse(text).problems, [])
        self.assertIn("[Install Kettle](", text)  # the shared " | Kettle" suffix is gone
        self.assertLess(text.index("## Guides"), text.index("## Optional"))
        with tempfile.TemporaryDirectory() as folder:
            write(pages, Path(folder))
            brew = (Path(folder) / "guides" / "brew.html.md").read_text()
        self.assertIn("| Green | 2m |", brew)


if __name__ == "__main__":
    unittest.main()
