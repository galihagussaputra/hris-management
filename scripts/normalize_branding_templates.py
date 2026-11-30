#!/usr/bin/env python3
"""Replace duplicated upstream favicon/theme markup with one shared include.

HRIS Management (2026-11-30). This is a one-way, auditable normalization of
vendored HTML. It removes only ``<link rel="...icon...">`` tags and static
``theme-color``/``msapplication-TileColor`` meta tags, then inserts the shared
``hris_branding/branding_head.html`` include at the first removed position.
Run after an upstream upgrade and review the diff before committing.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "backend"
INCLUDE = '{% include "hris_branding/branding_head.html" %}'
NOTICE = (
    "{% comment %} HRIS Management (2026-11-30): centralized branding head; "
    "upstream favicon/theme tags replaced. {% endcomment %}"
)

LINK_RE = re.compile(r"<link\b[^>]*>", re.IGNORECASE | re.DOTALL)
META_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE | re.DOTALL)
REL_RE = re.compile(r"""rel\s*=\s*["']([^"']*)["']""", re.IGNORECASE | re.DOTALL)
NAME_RE = re.compile(r"""name\s*=\s*["']([^"']*)["']""", re.IGNORECASE | re.DOTALL)


def find_matches(text: str):
    matches = []
    for match in LINK_RE.finditer(text):
        rel = REL_RE.search(match.group(0))
        if rel and "icon" in rel.group(1).lower():
            matches.append(match)
    for match in META_RE.finditer(text):
        name = NAME_RE.search(match.group(0))
        if name and name.group(1).lower() in {"theme-color", "msapplication-tilecolor"}:
            matches.append(match)
    return sorted(matches, key=lambda match: match.start())


def normalize(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if INCLUDE in text:
        return False
    matches = find_matches(text)
    if not matches:
        return False

    first = matches[0].start()
    line_start = text.rfind("\n", 0, first) + 1
    indent = re.match(r"[ \t]*", text[line_start:first]).group(0)
    cleaned = text
    for match in reversed(matches):
        cleaned = cleaned[: match.start()] + cleaned[match.end() :]
    insertion = f"{NOTICE}\n{indent}{INCLUDE}\n{indent}"
    cleaned = cleaned[:first] + insertion + cleaned[first:]
    path.write_text(cleaned, encoding="utf-8")
    return True


def main() -> None:
    changed = []
    for path in sorted(ROOT.rglob("*.html")):
        # Never rewrite vendored third-party assets or first-party templates.
        if "hris_branding" in path.parts or "static" in path.parts:
            continue
        if normalize(path):
            changed.append(str(path.relative_to(ROOT)))
    print(f"normalized={len(changed)}")
    for name in changed:
        print(name)


if __name__ == "__main__":
    main()
