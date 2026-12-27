from __future__ import annotations

import argparse
import sys
from itertools import chain
from pathlib import Path

from crawlquill import FetchError, fetch

from . import __version__, crawl, parse, write


def build(args) -> int:
    pages = crawl(args.url, limit=args.limit, delay=args.delay, log=lambda m: print(m, file=sys.stderr))
    if not pages:
        print(f"docsweft: no pages could be read from {args.url}", file=sys.stderr)
        return 1
    files = write(pages, args.output, args.title, args.description)
    before = sum(p.document.source_tokens for p in pages)
    after = sum(p.document.tokens for p in pages)
    print(files[0].read_text(encoding="utf-8"))
    print(f"{len(pages)} pages written to {args.output}/", file=sys.stderr)
    print(f"~{before:,} tokens of HTML -> ~{after:,} of Markdown", file=sys.stderr)
    return 0


def check(args) -> int:
    try:
        if args.source.startswith(("http://", "https://")):
            reply = fetch(args.source)
            if reply.status != 200:
                raise FetchError(f"{args.source} returned HTTP {reply.status}")
            text = reply.text
        else:
            text = Path(args.source).read_text(encoding="utf-8")
    except (FetchError, OSError) as error:
        print(f"docsweft: {error}", file=sys.stderr)
        return 1
    result = parse(text)
    if args.links:
        for link in chain.from_iterable(result.sections.values()):
            if link.url.startswith("http"):
                try:
                    status = fetch(link.url, retries=0).status
                except FetchError:
                    status = 0
                if status != 200:
                    result.problems.append(f"{link.url} returned {status or 'no response'}")
    total = sum(map(len, result.sections.values()))
    print(f"{result.title or '(no title)'}: {len(result.sections)} sections, {total} links")
    for problem in result.problems:
        print(f"  - {problem}")
    return int(bool(result.problems))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="docsweft", description="Generate and check llms.txt files.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(required=True, metavar="command")
    b = commands.add_parser("build", help="crawl a site and write llms.txt plus Markdown pages")
    b.add_argument("url")
    b.add_argument("-o", "--output", type=Path, default=Path("llms"), help="folder to write (default: llms)")
    b.add_argument("--limit", type=int, default=50, help="most pages to read (default 50)")
    b.add_argument("--delay", type=float, default=0.2, help="seconds between requests (default 0.2)")
    b.add_argument("--title", default="", help="override the site title")
    b.add_argument("--description", default="", help="override the site summary")
    b.set_defaults(run=build)
    c = commands.add_parser("check", help="lint an llms.txt file or URL")
    c.add_argument("source")
    c.add_argument("--links", action="store_true", help="also request every link")
    c.set_defaults(run=check)
    args = parser.parse_args(argv)
    return args.run(args)
