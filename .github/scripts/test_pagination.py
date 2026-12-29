"""Build the example site against local book fixtures, not a remote feed."""

from html.parser import HTMLParser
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

        for command in (
            ["hugo", "mod", "npm", "pack"],
            ["npm", "install", "--no-audit", "--no-fund"],
            ["hugo", "--gc", "--minify", "--panicOnWarning"],
        ):
            subprocess.run(command, cwd=site, check=True)

        public = site / "public"
        verify(public, "books")
        verify(public, "genres/fiction")
        short = Links(public / "genres/short/index.html")
        assert not any(link.get("rel") in ("next", "prev") for link in short.links)
        print("Book and genre pagination passed.")


if __name__ == "__main__":
    main()
