"""Write llms.txt and a Markdown twin for each page."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .crawl import Page

OPTIONAL = {"about", "careers", "contact", "imprint", "jobs", "legal", "press", "privacy", "terms"}


def twin_path(url: str) -> str:
    """Where a page's Markdown lives: /a.html -> /a.html.md, /a/ -> /a/index.html.md, /a -> /a.md"""
    path = urlsplit(url).path or "/"
    return path + ("index.html.md" if path.endswith("/") else ".md")


def _clean(text: str) -> str:
    return " ".join(text.split())


def summary(page: Page, limit: int = 160) -> str:
    """The meta description, or the first sentence of prose."""
    text = _clean(page.document.description)
    if not text:
        for block in page.document.markdown.split("\n\n"):
            if block[:1].isalnum():
                plain = _clean(re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", block).replace("*", "").replace("`", ""))
                text = re.split(r"(?<=[.!?])\s", plain)[0]
                break
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def _titles(pages: list[Page]) -> dict[str, str]:
    """Page titles without a suffix every page shares, such as " | Acme"."""
    titles = {p.url: _clean(p.document.title) or urlsplit(p.url).path for p in pages}
    endings = [m[0] for t in titles.values() if (m := re.search(r"\s+[|\u2013\u2014-]\s+[^|\u2013\u2014]+$", t))]
    for ending in set(endings):
        if endings.count(ending) >= 2 and endings.count(ending) >= len(pages) / 2:
            titles = {u: t.removesuffix(ending) for u, t in titles.items()}
    return {u: t.replace("[", "(").replace("]", ")") for u, t in titles.items()}


def section_of(url: str) -> str:
    parts = [unquote(p) for p in urlsplit(url).path.split("/") if p]
    first = parts[0].rsplit(".", 1)[0].lower() if parts else ""
    if first in OPTIONAL:
        return "Optional"
    return re.sub(r"[-_]+", " ", parts[0]).capitalize() if len(parts) > 1 else "Pages"


def llms_txt(pages: list[Page], title: str = "", description: str = "") -> str:
    """Build the index. The spec's "Optional" section holds what an agent can skip."""
    if not pages:
        raise ValueError("no pages to index")
    titles = _titles(pages)
    home, rest = pages[0], pages[1:]
    lines = [f"# {title or titles[home.url]}"]
    if text := description or summary(home):
        lines += ["", f"> {text}"]
    sections: dict[str, list[Page]] = defaultdict(list)
    for page in rest or [home]:
        sections[section_of(page.url)].append(page)
    order = sorted(sections, key=lambda s: (s == "Optional", s != "Pages", s))
    for name in order:
        lines += ["", f"## {name}", ""]
        for page in sorted(sections[name], key=lambda p: p.url):
            parts = urlsplit(page.url)
            note = summary(page)
            link = f"- [{titles[page.url]}]({parts.scheme}://{parts.netloc}{twin_path(page.url)})"
            lines.append(f"{link}: {note}" if note else link)
    return "\n".join(lines) + "\n"


def write(pages: list[Page], folder: Path, title: str = "", description: str = "") -> list[Path]:
    folder = folder.resolve()
    written = []
    for page in pages:
        target = (folder / unquote(twin_path(page.url)).lstrip("/")).resolve()
        if not target.is_relative_to(folder):  # a hostile URL must not write elsewhere
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page.document.markdown, encoding="utf-8")
        written.append(target)
    index = folder / "llms.txt"
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text(llms_txt(pages, title, description), encoding="utf-8")
    return [index, *written]
