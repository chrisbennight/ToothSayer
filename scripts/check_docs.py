#!/usr/bin/env python3
"""Validate local Markdown links, heading anchors and JSON examples."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"!?\[[^\]]*\]\((?P<target>[^)]+)\)")
REFERENCE_DEFINITION = re.compile(r"^ {0,3}\[[^\]]+\]:[ \t]*(?P<target>\S.*)$", re.MULTILINE)
LINE_ANCHOR = re.compile(r":\d+(?:#.*)?$")
REMOTE_SCHEMES = ("http://", "https://", "mailto:")
IGNORED_DIRECTORIES = frozenset({".git", ".worktrees", "build", ".venv"})


def heading_anchors(text: str) -> set[str]:
    """Collect GitHub-style heading anchors for a Markdown document."""
    anchors: set[str] = set()
    fenced = False
    for line in text.splitlines():
        if line.startswith(("```", "~~~")):
            fenced = not fenced
        if fenced or not re.match(r"^#{1,6}\s+", line):
            continue
        heading = re.sub(r"^#{1,6}\s+|\s+#+\s*$", "", line).lower()
        heading = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", heading)
        base = re.sub(r"[^\w\s-]", "", heading).replace(" ", "-")
        anchor = base
        suffix = 0
        while anchor in anchors:
            suffix += 1
            anchor = f"{base}-{suffix}"
        anchors.add(anchor)
    return anchors


def link_destination(raw: str) -> str:
    """Return a link's destination without angle brackets or an optional title."""
    raw = raw.strip()
    if raw.startswith("<"):
        end = raw.find(">")
        if end != -1:
            return raw[1:end]
    return raw.split(maxsplit=1)[0]


def markdown_files(root: Path = ROOT) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*.md")
        if IGNORED_DIRECTORIES.isdisjoint(path.relative_to(root).parts)
    )


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")

    for block in re.finditer(r"^```json\s*\n(.*?)^```\s*$", text, re.MULTILINE | re.DOTALL):
        try:
            json.loads(block.group(1))
        except json.JSONDecodeError:
            line = text[:block.start()].count("\n") + 1
            errors.append(f"{path.relative_to(ROOT)}: invalid JSON example at line {line}")

    matches = [*LINK.finditer(text), *REFERENCE_DEFINITION.finditer(text)]
    for match in matches:
        raw_target = match.group("target").strip()
        target = unquote(link_destination(raw_target))

        if target.startswith(REMOTE_SCHEMES):
            continue
        if LINE_ANCHOR.search(target):
            errors.append(f"{path.relative_to(ROOT)}: fragile line-number link: {raw_target}")
            continue

        file_part, _, fragment = target.partition("#")
        resolved = (path.parent / file_part).resolve() if file_part else path.resolve()
        try:
            resolved.relative_to(ROOT)
        except ValueError:
            errors.append(f"{path.relative_to(ROOT)}: link escapes repository: {raw_target}")
            continue
        if not resolved.exists():
            errors.append(f"{path.relative_to(ROOT)}: missing local link target: {raw_target}")
        elif fragment and resolved.suffix.lower() == ".md":
            if fragment not in heading_anchors(resolved.read_text(encoding="utf-8")):
                errors.append(f"{path.relative_to(ROOT)}: missing heading anchor: {raw_target}")

    return errors


def main() -> int:
    files = markdown_files()
    errors = [error for path in files for error in validate(path)]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"validated {len(files)} Markdown files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
