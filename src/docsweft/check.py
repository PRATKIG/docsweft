"""Parse and lint an llms.txt file."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

LINK = re.compile(r"^[-*]\s+\[([^\]]+)\]\(([^)\s]+)\)(?::\s*(.*))?$")


@dataclass
class Link:
    title: str
    url: str
    note: str = ""


@dataclass
class LlmsFile:
    title: str = ""
    summary: str = ""
    sections: dict[str, list[Link]] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


def parse(text: str) -> LlmsFile:
    result = LlmsFile()
    section: str | None = None
    urls: dict[str, int] = {}
    for number, raw in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            if result.title:
                result.problems.append(f"line {number}: second H1; the file needs exactly one")
            elif section is not None:
                result.problems.append(f"line {number}: the H1 must come first")
            result.title = result.title or line[2:].strip()
        elif line.startswith("## "):
            section = line[3:].strip()
            if section in result.sections:
                result.problems.append(f"line {number}: section '{section}' appears twice")
            result.sections.setdefault(section, [])
        elif line.startswith(">") and section is None:
            result.summary = f"{result.summary} {line[1:].strip()}".strip()
        elif section is not None:
            match = LINK.match(line)
            if not match:
                result.problems.append(f"line {number}: expected '- [title](url): note'")
                continue
            title, url, note = match[1], match[2], match[3] or ""
            if url in urls:
                result.problems.append(f"line {number}: {url} is already listed on line {urls[url]}")
            urls.setdefault(url, number)
            result.sections[section].append(Link(title, url, note))
    if not result.title:
        result.problems.insert(0, "missing H1 title")
    if not result.summary:
        result.problems.append("no '>' summary under the title")
    if not any(result.sections.values()):
        result.problems.append("no links listed")
    return result
