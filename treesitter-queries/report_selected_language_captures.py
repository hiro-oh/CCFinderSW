#!/usr/bin/env python3
"""Report captures used by selected tree-sitter query files."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Iterable


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
CAPTURE_RE = re.compile(r"@([A-Za-z_][A-Za-z0-9_.-]*)")
CATEGORY_COLUMNS = ("comment", "string", "reserved")

TARGET_LANGUAGES = (
    ("C", "c"),
    ("C++", "cpp"),
    ("C#", "csharp"),
    ("CSS", "css3"),
    ("JavaScript", "ecmascript"),
    ("Go", "golang"),
    ("html", "html"),
    ("Java", "java"),
    ("php", "php"),
    ("Python", "python"),
    ("Scala", "scala"),
    ("Verilog", "verilog"),
)

OUTPUT_COLUMNS = (
    "language",
    "config_key",
    "query",
    "capture_count",
    "captures",
    "comment",
    "string",
    "reserved",
    "comment_capture",
    "string_capture",
    "reserved_capture",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Report captures for the selected tree-sitter languages."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=REPO_ROOT / "treesitter-config.json",
        help="tree-sitter language config JSON file",
    )
    parser.add_argument(
        "--categories",
        type=Path,
        default=SCRIPT_DIR / "capture-categories.json",
        help="capture category JSON file",
    )
    parser.add_argument(
        "--markdown",
        type=Path,
        default=SCRIPT_DIR / "selected-language-captures.md",
        help="Markdown report output path",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=SCRIPT_DIR / "selected-language-captures.csv",
        help="CSV report output path",
    )
    return parser.parse_args()


def display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def resolve_repo_path(path: Path) -> Path:
    if path.is_absolute():
        return path
    return REPO_ROOT / path


def strip_query_comments(text: str) -> str:
    """Remove tree-sitter query comments while preserving quoted strings."""
    output: list[str] = []

    for line in text.splitlines():
        kept: list[str] = []
        in_string = False
        escaped = False
        for char in line:
            if escaped:
                kept.append(char)
                escaped = False
                continue
            if char == "\\" and in_string:
                kept.append(char)
                escaped = True
                continue
            if char == '"':
                kept.append(char)
                in_string = not in_string
                continue
            if char == ";" and not in_string:
                break
            kept.append(char)
        output.append("".join(kept))

    return "\n".join(output)


def extract_captures(query_path: Path) -> list[str]:
    text = query_path.read_text(encoding="utf-8", errors="replace")
    captures = CAPTURE_RE.findall(strip_query_comments(text))
    return sorted({f"@{capture}" for capture in captures})


def matching_captures(captures: Iterable[str], category_spec: dict) -> list[str]:
    exact = {f"@{capture}" for capture in category_spec.get("exact", [])}
    prefixes = [f"@{prefix}" for prefix in category_spec.get("prefix", [])]
    matches = []

    for capture in sorted(captures):
        if capture in exact or any(
            capture == prefix or capture.startswith(f"{prefix}.")
            for prefix in prefixes
        ):
            matches.append(capture)

    return matches


def build_rows(config: dict, categories: dict) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    for language, config_key in TARGET_LANGUAGES:
        if config_key not in config:
            raise SystemExit(f"Missing language config: {config_key}")

        query_path = resolve_repo_path(Path(config[config_key]["query"]))
        captures = extract_captures(query_path) if query_path.exists() else []
        category_captures = {
            category: matching_captures(captures, categories[category])
            for category in CATEGORY_COLUMNS
        }

        row = {
            "language": language,
            "config_key": config_key,
            "query": display_path(query_path),
            "capture_count": str(len(captures)),
            "captures": ", ".join(captures),
        }
        for category in CATEGORY_COLUMNS:
            row[category] = "yes" if category_captures[category] else "no"
            row[f"{category}_capture"] = ", ".join(category_captures[category])
        rows.append(row)

    return rows


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def markdown_capture_cell(value: str) -> str:
    if not value:
        return "-"
    return "`" + value.replace(", ", "`, `") + "`"


def write_markdown(
    path: Path,
    rows: list[dict[str, str]],
    config_path: Path,
    categories_path: Path,
) -> None:
    headers = (
        "language",
        "config_key",
        "capture_count",
        "captures",
        "comment_capture",
        "string_capture",
        "reserved_capture",
        "query",
    )
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as output:
        output.write("# Selected tree-sitter language capture report\n\n")
        output.write(
            f"Source: `{display_path(config_path)}`, "
            f"`{display_path(categories_path)}`.\n\n"
        )
        output.write("| " + " | ".join(headers) + " |\n")
        output.write("| " + " | ".join("---" for _ in headers) + " |\n")

        for row in rows:
            values = []
            for header in headers:
                value = row[header]
                if header == "captures" or header.endswith("_capture"):
                    value = markdown_capture_cell(value)
                elif header == "query":
                    value = f"`{value}`"
                values.append(value.replace("|", r"\|"))
            output.write("| " + " | ".join(values) + " |\n")


def main() -> None:
    args = parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    categories = json.loads(args.categories.read_text(encoding="utf-8"))

    rows = build_rows(config, categories)
    write_csv(args.csv, rows)
    write_markdown(args.markdown, rows, args.config, args.categories)
    print(f"Wrote {display_path(args.markdown)}")
    print(f"Wrote {display_path(args.csv)}")


if __name__ == "__main__":
    main()
