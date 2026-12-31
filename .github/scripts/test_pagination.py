"""Build the example site against local fixtures, not a remote book feed."""

from html.parser import HTMLParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import re
import sys
from threading import Thread
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]


class Links(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs))

    def has_link(self, rel, href):
        return any(link.get("rel") == rel and link.get("href") == href
                   for link in self.links)


def verify(public, section):
    first = Links(public / section / "index.html")
    second = Links(public / section / "page/2/index.html")
    assert first.has_link("next", f"/{section}/page/2/"), section
    assert second.has_link("prev", f"/{section}/"), section
    assert not second.has_link("next", f"/{section}/page/3/"), section


def main():
    with tempfile.TemporaryDirectory() as temporary:
        theme = Path(temporary) / "sleeve"
        # Keep the user's checkout clean, including when running this test locally.
        shutil.copytree(
            ROOT, theme,
            ignore=shutil.ignore_patterns(
                ".git", "node_modules", "public", "resources",
                "hugo_stats.json", ".hugo_build.lock",
                "packages", "package-lock.json", "pnpm-lock.yaml",
            ),
        )
        site = theme / "exampleSite"
        books = site / "content/books"
        # Replace the remote content adapter only in this isolated test copy.
        (books / "_content.gotmpl").unlink()
        for number in range(1, 11):
            genres = '["fiction", "short"]' if number == 1 else '["fiction"]'
            (books / f"book-{number:02}.md").write_text(
                f'+++\ntitle = "Book {number:02}"\n'
                f'date = 2026-01-01\nauthor = "Test Author"\ngenres = {genres}\n'
                '+++\nA local book review fixture.\n',
                encoding="utf-8",
            )

        # Exercise the bilingual, cross-page controls without changing the shipped demo.
        config = site / "hugo.toml"
        with config.open("a", encoding="utf-8") as file:
            file.write("""
[languages.en]
  locale = 'en'
  label = 'English'
  weight = 1
[languages.hr]
  locale = 'hr'
  label = 'Hrvatski'
  weight = 2
""")
        (site / "content/_index.hr.md").write_text(
            "+++\ntitle = 'Početna'\n+++\n", encoding="utf-8"
        )
        with (site / "content/about.md").open("a", encoding="utf-8") as file:
            file.write("\n[External example](https://example.net/)\n")
        for number in range(1, 10):
            (site / f"content/posts/fixture-{number}.md").write_text(
                f"+++\ntitle = 'Fixture {number}'\ndate = 2026-02-01\n+++\nTest fixture.\n",
                encoding="utf-8",
            )
        (site / "content/posts/accented.md").write_text(
            "+++\ntitle = 'Čarobni đurđevak'\ndate = 2026-01-01\n+++\nTest fixture.\n",
            encoding="utf-8",
        )

        for command in (
            ["hugo", "mod", "npm", "pack"],
            ["npm", "install", "--no-audit", "--no-fund"],
            ["hugo", "--gc", "--panicOnWarning", "--baseURL", "http://127.0.0.1/"],
        ):
            subprocess.run(command, cwd=site, check=True)

        public = site / "public"
        about = (public / "about/index.html").read_text(encoding="utf-8")
        external = re.search(r'<a href="https://example.net/"[^>]*>(.*?)</a>', about, re.S)
        assert external and external.group(1).endswith("</svg>"), (
            "External link icon must not introduce trailing whitespace"
        )
        subprocess.run(["hugo", "--gc", "--minify", "--panicOnWarning",
                        "--baseURL", "http://127.0.0.1/"], cwd=site, check=True)
        verify(public, "books")
        verify(public, "genres/fiction")
        short = Links(public / "genres/short/index.html")
        assert not any(link.get("rel") in ("next", "prev") for link in short.links)
        verify(public, "posts")
        print("Book, genre and post pagination passed.")
        if "--browser" in sys.argv:
            handler = partial(SimpleHTTPRequestHandler, directory=public)
            with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    qa = ROOT / ".github/qa"
                    env = dict(os.environ, SLEEVE_TEST_ORIGIN=f"http://127.0.0.1:{server.server_port}")
                    subprocess.run(
                        ["node", str(qa / "node_modules/@playwright/test/cli.js"),
                         "test", "--workers=1"],
                        cwd=qa, env=env, check=True,
                    )
                finally:
                    server.shutdown()
                    thread.join()


if __name__ == "__main__":
    main()
