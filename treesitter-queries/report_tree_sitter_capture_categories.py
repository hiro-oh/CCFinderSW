#!/usr/bin/env python3
"""Report capture-category coverage in tree-sitter highlight queries."""
# python3 treesitter-queries/report_tree_sitter_capture_categories.py

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Iterable


CATEGORY_COLUMNS = ("comment", "string", "reserved")
OUTPUT_COLUMNS = (
    "repository",
    "language",
    "query",
    "query_found",
    "capture_count",
    "captures",
    "comment",
    "string",
    "reserved",
    "comment_capture",
    "string_capture",
    "reserved_capture",
)
CAPTURE_RE = re.compile(r"@([A-Za-z_][A-Za-z0-9_.-]*)")
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DEFAULT_REPOSITORY_LIST = REPO_ROOT.parent / "ts-org-official-grammars.md"
NON_GRAMMAR_TREE_SITTER_REPOS = {
    "tree-sitter",
    "tree-sitter-cli",
    "tree-sitter.github.io",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Scan tree-sitter highlight queries and report whether configured "
            "capture categories are present."
        )
    )
    parser.add_argument(
        "--categories",
        type=Path,
        default=SCRIPT_DIR / "capture-categories.json",
        help="capture category JSON file",
    )
    parser.add_argument(
        "--grammars",
        type=Path,
        default=REPO_ROOT / "treesitter-grammars",
        help="tree-sitter grammars root directory",
    )
    parser.add_argument(
        "--repository-list",
        type=Path,
        default=DEFAULT_REPOSITORY_LIST,
        help=(
            "Markdown file listing tree-sitter organization repositories. "
            "When present, the report is limited to tree-sitter-* entries in it."
        ),
    )
    parser.add_argument(
        "--markdown",
        type=Path,
        default=SCRIPT_DIR / "capture-category-report.md",
        help="Markdown report output path",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=SCRIPT_DIR / "capture-category-report.csv",
        help="CSV report output path",
    )
    return parser.parse_args()


def strip_query_comments(text: str) -> str:
    """Remove tree-sitter query comments while preserving quoted strings."""
    output: list[str] = []
    in_string = False
    escaped = False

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


def repository_names(repository_list: Path, grammars_root: Path) -> list[str]:
    if repository_list.exists():
        text = repository_list.read_text(encoding="utf-8")
        names = re.findall(
            r"\[([^\]]+)\]\(https://github\.com/tree-sitter/[^)]+\)",
            text,
        )
        repositories = [
            name
            for name in names
            if name.startswith("tree-sitter-")
            and name not in NON_GRAMMAR_TREE_SITTER_REPOS
        ]
    else:
        repositories = [path.name for path in grammars_root.glob("tree-sitter-*")]

    return sorted(dict.fromkeys(repositories))


def highlight_query_paths(repository_path: Path) -> list[Path]:
    return sorted(repository_path.glob("**/highlight*.scm"))


def display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def language_name(repository: str) -> str:
    return repository.removeprefix("tree-sitter-")


def matching_captures(captures: Iterable[str], category_spec: dict) -> list[str]:
    exact = set(category_spec.get("exact", []))
    prefixes = category_spec.get("prefix", [])
    matches = []

    for capture in sorted(captures):
        if capture in exact or any(
            capture == prefix or capture.startswith(f"{prefix}.")
            for prefix in prefixes
        ):
            matches.append(f"@{capture}")

    return matches


def row_for_repository(
    repository: str,
    query_paths: list[Path],
    captures: set[str],
    categories: dict,
) -> dict[str, str]:
    category_captures = {
        category: matching_captures(captures, categories[category])
        for category in CATEGORY_COLUMNS
    }

    row = {
        "repository": repository,
        "language": language_name(repository),
        "query": ", ".join(display_path(path) for path in query_paths)
        if query_paths
        else "(no highlight query)",
        "query_found": "yes" if query_paths else "no",
        "capture_count": str(len(captures)),
        "captures": ", ".join(f"@{capture}" for capture in sorted(captures)),
    }
    for category in CATEGORY_COLUMNS:
        row[category] = "yes" if category_captures[category] else "no"
        row[f"{category}_capture"] = ", ".join(category_captures[category])
    return row


def build_rows(
    categories: dict,
    grammars_root: Path,
    repository_list: Path,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    for repository in repository_names(repository_list, grammars_root):
        repository_path = grammars_root / repository
        query_paths = highlight_query_paths(repository_path)
        captures: set[str] = set()
        if not query_paths:
            rows.append(row_for_repository(repository, query_paths, captures, categories))
            continue

        for query_path in query_paths:
            text = query_path.read_text(encoding="utf-8", errors="replace")
            captures.update(CAPTURE_RE.findall(strip_query_comments(text)))
        rows.append(row_for_repository(repository, query_paths, captures, categories))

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
    categories_path: Path,
    grammars_root: Path,
    repository_list: Path,
) -> None:
    headers = (
        "repository",
        "language",
        "query_found",
        "capture_count",
        "captures",
        "comment",
        "string",
        "reserved",
        "comment_capture",
        "string_capture",
        "reserved_capture",
        "query",
    )
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as output:
        output.write("# Tree-sitter highlight capture category report\n\n")
        output.write(
            f"Source: `{display_path(categories_path)}`; scanned "
            f"`{display_path(grammars_root)}/**/highlight*.scm`.\n\n"
        )
        if repository_list.exists():
            output.write(f"Repository list: `{display_path(repository_list)}`.\n\n")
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
    categories = json.loads(args.categories.read_text(encoding="utf-8"))
    missing_categories = [
        category for category in CATEGORY_COLUMNS if category not in categories
    ]
    if missing_categories:
        raise SystemExit(
            "Missing categories in "
            f"{args.categories}: {', '.join(missing_categories)}"
        )

    rows = build_rows(categories, args.grammars, args.repository_list)
    write_csv(args.csv, rows)
    write_markdown(
        args.markdown,
        rows,
        args.categories,
        args.grammars,
        args.repository_list,
    )
    print(f"Wrote {display_path(args.markdown)}")
    print(f"Wrote {display_path(args.csv)}")


if __name__ == "__main__":
    main()
