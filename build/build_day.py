#!/usr/bin/env python3
"""Scaffold a new Advent of Code day and register it with the Rust runner.

Usage:
    python build/build_day.py <year> <day>

Examples:
    python build/build_day.py 2026 1
    python build/build_day.py 2026 25

The script is idempotent: existing files are left untouched, and a day or year
that is already registered is not added twice.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
MAIN_RS = SRC_DIR / "main.rs"

DAY_TEMPLATE = """use std::fs;

pub fn run(file_path: &str) {
    let contents = fs::read_to_string(file_path).expect("File not found");

    let _ = contents; // TODO: parse the input

    println!("Part 1 Answer:");
    println!("Part 2 Answer:");
}
"""


def read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def newline_for(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def insert_before_year_default(text: str, line: str) -> tuple[str, bool]:
    """Insert `line` before the `_ =>` arm of `match year.as_str()`."""
    block = re.search(r"match\s+year\.as_str\(\)\s*\{", text)
    if block is None:
        return text, False

    body = text[block.end() :]
    default = re.search(r"^([ \t]*)_[ \t]*=>", body, re.MULTILINE)
    if default is None:
        return text, False

    start = block.end() + default.start()
    indent = default.group(1)
    newline = newline_for(text)
    return text[:start] + indent + line + newline + text[start:], True


def add_year_module_decl(text: str, day_str: str) -> tuple[str, bool]:
    """Add `pub mod dayNN;` to a year module if it is missing."""
    if re.search(rf"^[ \t]*pub[ \t]+mod[ \t]+day{day_str}[ \t]*;", text, re.MULTILINE):
        return text, False

    newline = newline_for(text)
    decl = f"pub mod day{day_str};"
    decls = list(
        re.finditer(r"^[ \t]*pub[ \t]+mod[ \t]+day\d+[ \t]*;", text, re.MULTILINE)
    )
    if decls:
        end = decls[-1].end()
        return text[:end] + newline + decl + text[end:], True

    run_fn = re.search(r"^[ \t]*pub[ \t]+fn[ \t]+run\b", text, re.MULTILINE)
    if run_fn:
        return text[: run_fn.start()] + decl + newline + newline + text[run_fn.start() :], True

    separator = "" if text.endswith(("\n", "\r")) else newline
    return text + separator + decl + newline, True


def add_year_match_arm(text: str, day_str: str) -> tuple[str, bool]:
    """Add `"NN" => dayNN::run(path),` to a year module if it is missing."""
    if re.search(rf'"{re.escape(day_str)}"[ \t]*=>', text, re.MULTILINE):
        return text, False

    arm = f'"{day_str}" => day{day_str}::run(path),'
    default = re.search(r"^([ \t]*)_[ \t]*=>", text, re.MULTILINE)
    if default is None:
        return text, False

    indent = default.group(1)
    newline = newline_for(text)
    return text[: default.start()] + indent + arm + newline + text[default.start() :], True


def add_main_module_decl(text: str, year: str) -> tuple[str, bool]:
    """Add `mod aoc_YYYY;` to main.rs if it is missing."""
    module = f"aoc_{year}"
    if re.search(rf"^[ \t]*mod[ \t]+{re.escape(module)}[ \t]*;", text, re.MULTILINE):
        return text, False

    newline = newline_for(text)
    decl = f"mod {module};"
    decls = list(
        re.finditer(r"^[ \t]*mod[ \t]+aoc_\d{4}[ \t]*;", text, re.MULTILINE)
    )
    if decls:
        end = decls[-1].end()
        return text[:end] + newline + decl + text[end:], True

    first_use = re.search(r"^[ \t]*use\b", text, re.MULTILINE)
    if first_use:
        return text[: first_use.start()] + decl + newline + text[first_use.start() :], True

    return decl + newline + text, True


def add_main_match_arm(text: str, year: str) -> tuple[str, bool]:
    """Add the year's dispatch arm to `match year.as_str()` if it is missing."""
    if re.search(rf'"{re.escape(year)}"[ \t]*=>[ \t]*aoc_{re.escape(year)}::run', text, re.MULTILINE):
        return text, False

    arm = f'"{year}" => aoc_{year}::run(&day_padded, &file_path),'
    return insert_before_year_default(text, arm)


def default_year_module(year_dir: Path) -> str:
    """Build a year module that routes every existing day folder."""
    days = sorted(
        int(path.name[3:])
        for path in year_dir.glob("day[0-9][0-9]")
        if path.is_dir()
    )
    if not days:
        days = [1]

    lines = [f"pub mod day{day:02d};" for day in days]
    lines.extend(
        [
            "",
            "pub fn run(day: &str, path: &str) {",
            "    match day {",
        ]
    )
    lines.extend(f'        "{day:02d}" => day{day:02d}::run(path),' for day in days)
    lines.extend(
        [
            '        _ => println!("waiting for the solution"),',
            "    }",
            "}",
        ]
    )
    return "\n".join(lines) + "\n"


def scaffold(year: str, day: int) -> list[str]:
    """Create/update files for the given year and day. Returns log messages."""
    messages: list[str] = []
    day_str = f"{day:02d}"
    year_dir = SRC_DIR / f"aoc_{year}"
    day_dir = year_dir / f"day{day_str}"

    day_dir.mkdir(parents=True, exist_ok=True)

    day_mod = day_dir / "mod.rs"
    if day_mod.exists():
        messages.append(f"kept     {day_mod.relative_to(REPO_ROOT)}")
    else:
        write_text(day_mod, DAY_TEMPLATE)
        messages.append(f"created  {day_mod.relative_to(REPO_ROOT)}")

    for filename in ("test.txt", "input.txt"):
        path = day_dir / filename
        if path.exists():
            messages.append(f"kept     {path.relative_to(REPO_ROOT)}")
        else:
            path.touch()
            messages.append(f"created  {path.relative_to(REPO_ROOT)}")

    year_mod = year_dir / "mod.rs"
    if year_mod.exists():
        text = read_text(year_mod)
        original = text
        text, _ = add_year_module_decl(text, day_str)
        text, arm_added = add_year_match_arm(text, day_str)
        if text != original:
            write_text(year_mod, text)
            messages.append(f"updated  {year_mod.relative_to(REPO_ROOT)}")
        else:
            messages.append(f"kept     {year_mod.relative_to(REPO_ROOT)}")
        if not arm_added and not re.search(rf'"{day_str}"[ \t]*=>', text):
            messages.append(
                f"warning  no `_ =>` arm in {year_mod.relative_to(REPO_ROOT)}; "
                f'add "{day_str}" => day{day_str}::run(path), manually'
            )
    else:
        write_text(year_mod, default_year_module(year_dir))
        messages.append(f"created  {year_mod.relative_to(REPO_ROOT)}")

    main_text = read_text(MAIN_RS)
    original_main = main_text
    main_text, _ = add_main_module_decl(main_text, year)
    main_text, arm_added = add_main_match_arm(main_text, year)
    if main_text != original_main:
        write_text(MAIN_RS, main_text)
        messages.append("updated  src/main.rs")
    else:
        messages.append("kept     src/main.rs")
    if not arm_added and not re.search(
        rf'"{re.escape(year)}"[ \t]*=>[ \t]*aoc_{re.escape(year)}::run', main_text, re.MULTILINE
    ):
        messages.append(
            "warning  no year dispatch arm in src/main.rs; "
            f'add "{year}" => aoc_{year}::run(&day_padded, &file_path), manually'
        )

    return messages


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scaffold an Advent of Code day and register it with the runner."
    )
    parser.add_argument("year", help="four-digit year, e.g. 2026")
    parser.add_argument("day", help="day number, 01-30")
    args = parser.parse_args(argv)

    if not re.fullmatch(r"\d{4}", args.year):
        parser.error(f"year must be four digits, got {args.year!r}")

    try:
        day = int(args.day)
    except ValueError:
        parser.error(f"day must be a number, got {args.day!r}")

    if not 1 <= day <= 30:
        parser.error(f"day must be between 01 and 30, got {args.day!r}")

    return argparse.Namespace(year=args.year, day=day)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)

    if not MAIN_RS.is_file():
        print(f"error: {MAIN_RS} not found; is this the repository checkout?", file=sys.stderr)
        return 1

    print(f"Scaffolding AoC {args.year} day {args.day:02d}")
    for message in scaffold(args.year, args.day):
        print(f"  {message}")

    if args.day > 25:
        print("  warning  src/main.rs currently rejects days above 25")

    print()
    print(f"Run it with: cargo run -- {args.year} {args.day} test")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
