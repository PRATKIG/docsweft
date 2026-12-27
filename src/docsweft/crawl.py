"""Collect the pages of one site, politely."""

from __future__ import annotations

import re
import time
from collections import deque
from dataclasses import dataclass
from urllib.parse import urldefrag, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from crawlquill import Document, FetchError, convert, fetch
from crawlquill.dom import parse

AGENT = "docsweft"
SKIP_EXTENSIONS = re.compile(
    r"\.(?:avif|css|csv|docx?|gif|gz|ico|jpe?g|js|json|md|mp[34]|pdf|png|svg|txt|webp|woff2?|xlsx?|xml|zip)$", re.I
)


@dataclass
class Page:
    url: str
    document: Document


def normalise(url: str) -> str:
    """Drop fragments, queries and index.html, so each page is visited once."""
    parts = urlsplit(urldefrag(url)[0])
    path = re.sub(r"/index\.html?$", "/", parts.path) or "/"
    return f"{parts.scheme}://{parts.netloc.lower()}{path}"


def _robots(root: str) -> RobotFileParser:
    rules = RobotFileParser()
    try:
        reply = fetch(urljoin(root, "/robots.txt"))
        rules.parse(reply.text.splitlines() if reply.status == 200 else [])
    except FetchError:
        rules.parse([])
    return rules


def _sitemap(root: str, limit: int) -> list[str]:
    """URLs from sitemap.xml, following one level of sitemap index."""
    found: list[str] = []
    queue = [urljoin(root, "/sitemap.xml")]
    for _ in range(2):
        nested: list[str] = []
        for address in queue[:20]:
            try:
                reply = fetch(address)
            except FetchError:
                continue
            if reply.status != 200:
                continue
            urls = [u.strip().replace("&amp;", "&") for u in re.findall(r"<loc>\s*(.*?)\s*</loc>", reply.text, re.S)]
            if "<sitemapindex" in reply.text:
                nested.extend(urls)
            else:
                found.extend(urls)
            if len(found) >= limit:
                return found[:limit]
        queue = nested
    return found


def _links(html: str, base: str) -> list[str]:
    return [urljoin(base, a.attrs["href"]) for a in parse(html).find_all("a") if a.attrs.get("href")]


def crawl(start: str, *, limit: int = 50, delay: float = 0.2, log=lambda message: None) -> list[Page]:
    """Breadth-first from the start page, then the sitemap. Stays on one host and obeys robots.txt."""
    start = normalise(start)
    host = urlsplit(start).netloc
    rules = _robots(start)
    queue = deque([start])
    from_sitemap = deque(normalise(u) for u in _sitemap(start, limit * 2))
    seen: set[str] = set()
    pages: list[Page] = []
    while (queue or from_sitemap) and len(pages) < limit:
        url = queue.popleft() if queue else from_sitemap.popleft()
        if url in seen or urlsplit(url).netloc != host or SKIP_EXTENSIONS.search(urlsplit(url).path):
            continue
        seen.add(url)
        if not rules.can_fetch(AGENT, url):
            log(f"skipped by robots.txt: {url}")
            continue
        if pages:
            time.sleep(delay)
        try:
            reply = fetch(url)
        except FetchError as error:
            log(str(error))
            continue
        final = normalise(reply.url)
        if reply.status != 200 or reply.content_type != "text/html" or urlsplit(final).netloc != host:
            log(f"skipped ({reply.status} {reply.content_type}): {url}")
            continue
        if final != url and final in seen:
            continue
        seen.add(final)
        html = reply.text
        pages.append(Page(final, convert(html, final)))
        queue.extend(normalise(u) for u in _links(html, final) if u.startswith("http"))
    return pages
