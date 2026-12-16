#!/usr/bin/env python3
"""scripts/changelog.py — add [Unreleased] entries and keep CHANGELOG.md inside its line budget.

Why this exists: CHANGELOG.md is the canonical history, and every agent session
reads its head. It grows by one bullet per behaviour change and nothing ever
moves the released sections out, so the file an agent cannot afford to read is
the one file every agent must read. The rot is mechanical: past the budget
(default 1500 lines) everything older than the newest release moves to
docs/changelogs/CHANGELOG-<year>.md and a pointer stays behind, so the head of
the file keeps its shape — [Unreleased] plus the current release.

Usage:
    ./scripts/changelog.py add added|changed|fixed "summary" [--body "why"]
    ./scripts/changelog.py check [--limit N]     # exit 1 when over budget
    ./scripts/changelog.py rotate [--limit N]    # archive older releases
    ./scripts/changelog.py --help

Order inside [Unreleased] is Keep a Changelog's: Added, Changed, Deprecated,
Removed, Fixed, Security. No third-party dependencies — any python3 will do.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CHANGELOG = REPO_ROOT / "CHANGELOG.md"
ARCHIVE_DIR = REPO_ROOT / "docs" / "changelogs"
DEFAULT_LIMIT = 1500

# Keep a Changelog order. A new subsection is inserted in this order, never appended.
ORDER = ("Added", "Changed", "Deprecated", "Removed", "Fixed", "Security")
ALIASES = {name.lower(): name for name in ORDER}

UNRELEASED_RE = re.compile(r"^## \[Unreleased\]")
RELEASE_RE = re.compile(r"^## \[(?P<version>[^\]]+)\](?P<rest>.*)$")
SUBSECTION_RE = re.compile(r"^### (?P<name>[A-Za-z]+)")
YEAR_RE = re.compile(r"\b(\d{4})-\d{2}-\d{2}\b")


def read_lines() -> list[str]:
    if not CHANGELOG.exists():
        raise SystemExit(f"changelog.py: {CHANGELOG} does not exist")
    return CHANGELOG.read_text(encoding="utf-8").splitlines(keepends=True)


def write_lines(lines: list[str]) -> None:
    CHANGELOG.write_text("".join(lines), encoding="utf-8")


def unreleased_span(lines: list[str]) -> tuple[int, int]:
    """Return (heading index, end index) of the [Unreleased] block."""
    start = next((i for i, line in enumerate(lines) if UNRELEASED_RE.match(line)), None)
    if start is None:
        raise SystemExit("changelog.py: no '## [Unreleased]' heading in CHANGELOG.md")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start, end


def cmd_add(kind: str, summary: str, body: str | None) -> int:
    name = ALIASES.get(kind.strip().lower())
    if name is None:
        raise SystemExit(f"changelog.py: unknown section {kind!r}; use one of {', '.join(ALIASES)}")
    if not summary.strip():
        raise SystemExit("changelog.py: the summary is empty")

    lines = read_lines()
    start, end = unreleased_span(lines)

    bullet = [f"- {summary.strip()}\n"]
    for chunk in (body or "").strip().splitlines():
        bullet.append(f"  {chunk.strip()}\n" if chunk.strip() else "\n")
    if any(line == bullet[0] for line in lines[start:end]):
        print("ok   entry already present")
        return 0

    heading = next(
        (i for i in range(start + 1, end)
         if (match := SUBSECTION_RE.match(lines[i])) and match.group("name") == name),
        None,
    )

    if heading is not None:
        # Top of the existing list: after the heading and its blank line.
        position = heading + 1
        while position < end and not lines[position].strip():
            position += 1
        lines[position:position] = bullet
    else:
        # A new subsection, placed in Keep a Changelog order.
        position = end
        rank = ORDER.index(name)
        for index in range(start + 1, end):
            match = SUBSECTION_RE.match(lines[index])
            if match and match.group("name") in ORDER and ORDER.index(match.group("name")) > rank:
                position = index
                break
        block = [f"### {name}\n", "\n", *bullet, "\n"]
        if position > 0 and lines[position - 1].strip() and position == end:
            block.insert(0, "\n")
        lines[position:position] = block

    write_lines(lines)
    print(f"ok   added to [Unreleased] {name}")
    return 0


def cmd_check(limit: int) -> int:
    lines = read_lines()
    if len(lines) <= limit:
        print(f"ok   CHANGELOG.md {len(lines)}/{limit} lines")
        return 0
    print(f"FAIL CHANGELOG.md is {len(lines)} lines, budget {limit}", file=sys.stderr)
    print("     run ./scripts/changelog.py rotate to archive the older releases", file=sys.stderr)
    return 1


def cmd_rotate(limit: int) -> int:
    lines = read_lines()
    if len(lines) <= limit:
        print(f"ok   CHANGELOG.md {len(lines)}/{limit} lines — nothing to rotate")
        return 0

    releases = [i for i, line in enumerate(lines) if RELEASE_RE.match(line)]
    if len(releases) < 2:
        print("ok   only the newest release is in the file — nothing to rotate")
        return 0

    # Keep [Unreleased] and the newest release; archive everything after that.
    keep_from = releases[1]
    archived = lines[keep_from:]
    year_match = YEAR_RE.search(archived[0]) or YEAR_RE.search(next(
        (line for line in archived if RELEASE_RE.match(line)), ""))
    year = year_match.group(1) if year_match else "archive"

    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    archive_path = ARCHIVE_DIR / f"CHANGELOG-{year}.md"
    relative = archive_path.relative_to(REPO_ROOT).as_posix()

    title = f"# Changelog archive — {year}\n\n"
    link_back = (f"Current history: [CHANGELOG.md](../../CHANGELOG.md). "
                 f"Index: [docs/changelogs/README.md](README.md).\n\n")
    body = "".join(archived).lstrip("\n")
    if archive_path.exists():
        archive_path.write_text(
            archive_path.read_text(encoding="utf-8").rstrip("\n") + "\n\n---\n\n" + body,
            encoding="utf-8",
        )
    else:
        archive_path.write_text(title + link_back + "---\n\n" + body, encoding="utf-8")

    head = lines[:keep_from]
    while head and not head[-1].strip():
        head.pop()
    pointer = (f"\nOlder releases live in [`docs/changelogs/`](docs/changelogs/README.md) — "
               f"[CHANGELOG-{year}.md]({relative}).\n")
    write_lines(head + [pointer])

    print(f"ok   archived {len(archived)} lines to {relative}; "
          f"CHANGELOG.md is now {len(head) + 1} lines")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Add [Unreleased] changelog entries and keep CHANGELOG.md inside its line budget.")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="insert a bullet under [Unreleased]")
    add.add_argument("section", help="added | changed | deprecated | removed | fixed | security")
    add.add_argument("summary", help="the one-line entry, without the leading dash")
    add.add_argument("--body", help="optional explanation, written as indented continuation lines")

    for name, text in (("check", "fail when CHANGELOG.md is over its line budget"),
                       ("rotate", "archive the releases older than the newest one")):
        command = sub.add_parser(name, help=text)
        command.add_argument("--limit", type=int, default=DEFAULT_LIMIT,
                             help=f"line budget (default {DEFAULT_LIMIT})")

    args = parser.parse_args(argv)
    if args.command == "add":
        return cmd_add(args.section, args.summary, args.body)
    if args.command == "check":
        return cmd_check(args.limit)
    return cmd_rotate(args.limit)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
