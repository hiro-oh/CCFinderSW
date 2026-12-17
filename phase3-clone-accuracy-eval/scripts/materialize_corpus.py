#!/usr/bin/env python3
"""Materialize the Phase 3 C/Python mutation corpora.

C comes from Svajlenko's published MutationInjectionFramework corpus.
Python is a transparent port of the same ten Type-1/Type-2 edit classes,
applied to fragments selected from a pinned CPython checkout.
"""

from __future__ import annotations

import argparse
import ast
import csv
import io
import json
import keyword
import random
import re
import shutil
import tarfile
import textwrap
import tokenize
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional


SEED = 20260702
SAMPLE_COUNT = 20
DISTRACTOR_COUNT = 4

OPERATORS = [
    (1, "mCC_BT", 1, "comment added between tokens"),
    (2, "mCC_EOL", 1, "comment added at end of line"),
    (3, "mCF_A", 1, "formatting newline added"),
    (4, "mCF_R", 1, "formatting newline removed"),
    (5, "mCW_A", 1, "whitespace added"),
    (6, "mCW_R", 1, "whitespace removed"),
    (7, "mSRI", 2, "systematic identifier rename"),
    (8, "mARI", 2, "single identifier occurrence renamed"),
    (9, "mRL_N", 2, "number literal changed"),
    (10, "mRL_S", 2, "string literal changed"),
]


@dataclass(frozen=True)
class Fragment:
    source: str
    origin: str
    start_line: int
    end_line: int


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if value.endswith("\n") else value + "\n", encoding="utf-8")


def clean_generated(root: Path) -> None:
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)


def materialize_c(args: argparse.Namespace, out: Path, rows: list[dict[str, str]]) -> None:
    archives = {
        "block": (Path(args.mif) / "corpora" / "CBlocks.tar.gz", "CBlocks_250x10"),
        "function": (Path(args.mif) / "corpora" / "CFunctions.tar.gz", "CFunctions_250x10"),
    }
    rng = random.Random(SEED)
    selected = sorted(rng.sample(range(1, 251), SAMPLE_COUNT))
    remaining = [value for value in range(1, 251) if value not in selected]
    distractors = sorted(rng.sample(remaining, DISTRACTOR_COUNT))

    for granularity, (archive, prefix) in archives.items():
        with tarfile.open(archive, "r:gz") as tf:
            originals = {
                fragment_id: read_tar_text(tf, f"{prefix}/fragments/{fragment_id}")
                for fragment_id in selected + distractors
            }
            for op_id, op_name, clone_type, description in OPERATORS:
                for fragment_id in selected:
                    mutant_id = (fragment_id - 1) * 15 + op_id
                    mutant = read_tar_text(tf, f"{prefix}/mutantfragments/{mutant_id}")
                    case_id = f"c_{granularity}_{fragment_id:03d}_{op_name}"
                    case_dir = out / "c" / granularity / op_name / case_id
                    write_text(case_dir / "original.c", originals[fragment_id])
                    write_text(case_dir / "mutant.c", mutant)
                    for index, distractor_id in enumerate(distractors, 1):
                        write_text(case_dir / f"distractor_{index:02d}.c", originals[distractor_id])
                    rows.append({
                        "case_id": case_id,
                        "language": "c",
                        "granularity": granularity,
                        "operator_id": str(op_id),
                        "operator": op_name,
                        "clone_type": str(clone_type),
                        "description": description,
                        "origin": f"MutationInjectionFramework:{prefix}:fragment:{fragment_id}",
                        "original_lines": str(line_count(originals[fragment_id])),
                        "mutant_lines": str(line_count(mutant)),
                        "case_dir": str(case_dir.relative_to(out.parent)),
                    })


def read_tar_text(tf: tarfile.TarFile, name: str) -> str:
    member = tf.extractfile(name)
    if member is None:
        raise FileNotFoundError(name)
    return member.read().decode("utf-8", errors="replace")


def line_count(source: str) -> int:
    return len(source.splitlines()) or 1


def python_token_count(source: str) -> int:
    try:
        return sum(
            token.type not in {tokenize.ENCODING, tokenize.ENDMARKER, tokenize.NL,
                               tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
                               tokenize.COMMENT}
            for token in tokenize.generate_tokens(io.StringIO(source).readline)
        )
    except (tokenize.TokenError, IndentationError):
        return 0


def python_significant_tokens(source: str, normalize: bool = False) -> list[tuple[int, str]]:
    ignored = {tokenize.ENCODING, tokenize.ENDMARKER, tokenize.NL, tokenize.NEWLINE,
               tokenize.INDENT, tokenize.DEDENT, tokenize.COMMENT}
    output = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type in ignored:
            continue
        value = token.string
        if normalize and token.type == tokenize.NAME and not keyword.iskeyword(value):
            value = "$IDENT"
        elif normalize and token.type == tokenize.NUMBER:
            value = "$NUMBER"
        elif normalize and token.type == tokenize.STRING:
            value = "$STRING"
        output.append((token.type, value))
    return output


def python_candidates(cpython: Path, granularity: str) -> list[Fragment]:
    candidates: list[Fragment] = []
    for path in sorted((cpython / "Lib").rglob("*.py")):
        if any(part in {"test", "tests", "idlelib", "tkinter"} for part in path.parts):
            continue
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source)
        except (OSError, UnicodeDecodeError, SyntaxError):
            continue
        lines = source.splitlines()
        nodes: Iterable[ast.AST]
        if granularity == "function":
            nodes = (node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)))
        else:
            nodes = (node for node in ast.walk(tree)
                     if isinstance(node, (ast.If, ast.For, ast.While, ast.With, ast.Try)))
        for node in nodes:
            if granularity == "function":
                start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
                end = getattr(node, "end_lineno", None)
                if end is None:
                    continue
                snippet = textwrap.dedent("\n".join(lines[start - 1:end])) + "\n"
            else:
                body = getattr(node, "body", None)
                if not body:
                    continue
                start = body[0].lineno
                end = getattr(body[-1], "end_lineno", None)
                if end is None:
                    continue
                body_source = textwrap.dedent("\n".join(lines[start - 1:end]))
                snippet = "def benchmark_block():\n" + textwrap.indent(body_source, "    ") + "\n"
            nlines = line_count(snippet)
            if not (15 <= nlines <= 200 and 100 <= python_token_count(snippet) <= 2000):
                continue
            try:
                ast.parse(snippet)
            except SyntaxError:
                continue
            origin = f"cpython:{path.relative_to(cpython)}:{start}-{end}"
            candidates.append(Fragment(snippet, origin, start, end))
    return candidates


def mutate_lines(source: str, change: Callable[[list[str]], Optional[list[str]]]) -> Optional[str]:
    lines = source.splitlines()
    changed = change(lines)
    if changed is None:
        return None
    result = "\n".join(changed) + "\n"
    return valid_mutation(source, result)


def valid_mutation(original: str, mutant: str) -> Optional[str]:
    if mutant == original:
        return None
    try:
        ast.parse(mutant)
    except SyntaxError:
        return None
    return mutant


def interior_indices(lines: list[str]) -> range:
    """Indices in the middle 70%, matching the MIF 0.15 containment setting."""
    start = max(1, int(len(lines) * 0.15))
    end = min(len(lines), max(start + 1, int(len(lines) * 0.85) + 1))
    return range(start, end)


def m_comment_between(source: str) -> Optional[str]:
    def change(lines: list[str]) -> Optional[list[str]]:
        for index in interior_indices(lines):
            stripped = lines[index].strip()
            if stripped and not stripped.startswith(("#", "@")):
                indent = lines[index][:-len(lines[index].lstrip())]
                return lines[:index] + [indent + "# phase3 mutation"] + lines[index:]
        return None
    return mutate_lines(source, change)


def m_comment_eol(source: str) -> Optional[str]:
    def change(lines: list[str]) -> Optional[list[str]]:
        for index in interior_indices(lines):
            stripped = lines[index].strip()
            if stripped and not stripped.startswith(("#", "@")) and not stripped.endswith("\\"):
                candidate = lines.copy()
                candidate[index] += "  # phase3 mutation"
                return candidate
        return None
    return mutate_lines(source, change)


def m_format_add(source: str) -> Optional[str]:
    def change(lines: list[str]) -> Optional[list[str]]:
        if len(lines) < 3:
            return None
        index = max(1, len(lines) // 2)
        return lines[:index] + [""] + lines[index:]
    return mutate_lines(source, change)


def m_format_remove(source: str) -> Optional[str]:
    def change(lines: list[str]) -> Optional[list[str]]:
        for index in interior_indices(lines):
            if index + 1 >= len(lines):
                continue
            left, right = lines[index], lines[index + 1]
            if not left.strip() or not right.strip():
                continue
            # Remove only a non-significant newline within a logical line.
            # No semicolon or other syntax token is introduced.
            if not left.rstrip().endswith(("\\", ",", "(", "[", "{", "+", "-", "*", "/", "%", "|", "&")):
                continue
            if right.lstrip().startswith(("#", "elif ", "else:", "except", "finally:")):
                continue
            candidate = lines[:index] + [left.rstrip(" \\") + " " + right.lstrip()] + lines[index + 2:]
            result = valid_mutation(source, "\n".join(candidate) + "\n")
            if result is not None:
                return candidate
        return None
    return mutate_lines(source, change)


def m_whitespace_add(source: str) -> Optional[str]:
    lines = source.splitlines(keepends=True)
    start = sum(len(line) for line in lines[:max(1, int(len(lines) * 0.15))])
    end = sum(len(line) for line in lines[:max(2, int(len(lines) * 0.85) + 1)])
    for pattern in (r"(?<![<>=!])=(?!=)", r"\+", r"-"):
        match = re.search(pattern, source[start:end])
        if match:
            left, right = start + match.start(), start + match.end()
            mutant = source[:left] + "  " + match.group() + "  " + source[right:]
            valid = valid_mutation(source, mutant)
            if valid is not None:
                return valid
    return None


def m_whitespace_remove(source: str) -> Optional[str]:
    lines = source.splitlines(keepends=True)
    start = sum(len(line) for line in lines[:max(1, int(len(lines) * 0.15))])
    end = sum(len(line) for line in lines[:max(2, int(len(lines) * 0.85) + 1)])
    for pattern, replacement in ((r"\s+(=|\+|-)\s+", r"\1"), (r",\s+", ",")):
        middle, count = re.subn(pattern, replacement, source[start:end], count=1)
        mutant = source[:start] + middle + source[end:]
        if count:
            valid = valid_mutation(source, mutant)
            if valid is not None:
                return valid
    return None


def token_mutation(source: str, kind: str) -> Optional[str]:
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except tokenize.TokenError:
        return None
    source_lines = line_count(source)
    first_line = max(2, int(source_lines * 0.15) + 1)
    last_line = max(first_line, int(source_lines * 0.85) + 1)
    in_middle = lambda token: first_line <= token.start[0] <= last_line
    names = [token.string for token in tokens
             if token.type == tokenize.NAME and not keyword.iskeyword(token.string) and in_middle(token)]
    target: Optional[str] = None
    target_index: Optional[int] = None
    replacement = ""
    if kind == "systematic_name":
        target = next((name for name in names if names.count(name) >= 2 and name != "benchmark_block"), None)
        replacement = "phase3_systematic_name"
    elif kind == "single_name":
        target = next((name for name in names if name != "benchmark_block"), None)
        replacement = "phase3_single_name"
        if target is not None:
            target_index = next(i for i, token in enumerate(tokens)
                                if token.type == tokenize.NAME and token.string == target and in_middle(token))
    elif kind == "number":
        target_index = next((i for i, token in enumerate(tokens)
                             if token.type == tokenize.NUMBER and in_middle(token)), None)
        replacement = "3142"
    elif kind == "string":
        target_index = next((i for i, token in enumerate(tokens)
                             if token.type == tokenize.STRING and "\n" not in token.string and in_middle(token)), None)
        replacement = "'phase3_literal'"
    changed: list[tokenize.TokenInfo] = []
    for index, token in enumerate(tokens):
        replace = False
        if kind == "systematic_name" and target is not None:
            replace = token.type == tokenize.NAME and token.string == target
        elif target_index is not None:
            replace = index == target_index
        changed.append(token._replace(string=replacement) if replace else token)
    if target is None and target_index is None:
        return None
    try:
        mutant = tokenize.untokenize(changed)
    except (ValueError, tokenize.TokenError):
        return None
    return valid_mutation(source, mutant)


PY_MUTATORS: list[Callable[[str], Optional[str]]] = [
    m_comment_between,
    m_comment_eol,
    m_format_add,
    m_format_remove,
    m_whitespace_add,
    m_whitespace_remove,
    lambda source: token_mutation(source, "systematic_name"),
    lambda source: token_mutation(source, "single_name"),
    lambda source: token_mutation(source, "number"),
    lambda source: token_mutation(source, "string"),
]


def materialize_python(args: argparse.Namespace, out: Path, rows: list[dict[str, str]]) -> None:
    cpython = Path(args.cpython)
    rng = random.Random(SEED)
    for granularity in ("block", "function"):
        candidates = python_candidates(cpython, granularity)
        rng.shuffle(candidates)
        accepted: list[tuple[Fragment, list[str]]] = []
        for fragment in candidates:
            mutations = [mutator(fragment.source) for mutator in PY_MUTATORS]
            concrete = [value for value in mutations if value is not None]
            if len(concrete) == len(OPERATORS):
                original_tokens = python_significant_tokens(fragment.source)
                type1_ok = all(python_significant_tokens(value) == original_tokens
                               for value in concrete[:6])
                normalized = python_significant_tokens(fragment.source, normalize=True)
                type2_ok = all(python_significant_tokens(value, normalize=True) == normalized
                               for value in concrete[6:])
                if type1_ok and type2_ok:
                    accepted.append((fragment, concrete))
            if len(accepted) >= SAMPLE_COUNT + DISTRACTOR_COUNT:
                break
        if len(accepted) < SAMPLE_COUNT + DISTRACTOR_COUNT:
            raise RuntimeError(f"not enough Python {granularity} fragments: {len(accepted)}")
        selected = accepted[:SAMPLE_COUNT]
        distractors = [item[0] for item in accepted[SAMPLE_COUNT:SAMPLE_COUNT + DISTRACTOR_COUNT]]
        for fragment_index, (fragment, mutations) in enumerate(selected, 1):
            for op_index, (op_id, op_name, clone_type, description) in enumerate(OPERATORS):
                mutant = mutations[op_index]
                case_id = f"python_{granularity}_{fragment_index:03d}_{op_name}"
                case_dir = out / "python3" / granularity / op_name / case_id
                write_text(case_dir / "original.py", fragment.source)
                write_text(case_dir / "mutant.py", mutant)
                for index, distractor in enumerate(distractors, 1):
                    write_text(case_dir / f"distractor_{index:02d}.py", distractor.source)
                rows.append({
                    "case_id": case_id,
                    "language": "python3",
                    "granularity": granularity,
                    "operator_id": str(op_id),
                    "operator": op_name,
                    "clone_type": str(clone_type),
                    "description": description,
                    "origin": fragment.origin,
                    "original_lines": str(line_count(fragment.source)),
                    "mutant_lines": str(line_count(mutant)),
                    "case_dir": str(case_dir.relative_to(out.parent)),
                })


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mif", required=True, help="MutationInjectionFramework checkout")
    parser.add_argument("--cpython", required=True, help="CPython checkout")
    parser.add_argument("--output", default="phase3-clone-accuracy-eval/datasets")
    args = parser.parse_args()
    out = Path(args.output).resolve()
    clean_generated(out)
    rows: list[dict[str, str]] = []
    materialize_c(args, out, rows)
    materialize_python(args, out, rows)
    manifest = out.parent / "manifest.csv"
    with manifest.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metadata = {
        "seed": SEED,
        "sample_count_per_language_granularity": SAMPLE_COUNT,
        "distractor_count_per_case": DISTRACTOR_COUNT,
        "mif_commit": git_head(Path(args.mif)),
        "cpython_commit": git_head(Path(args.cpython)),
        "case_count": len(rows),
    }
    (out.parent / "corpus-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))


def git_head(path: Path) -> str:
    head = path / ".git" / "HEAD"
    value = head.read_text(encoding="utf-8").strip()
    if value.startswith("ref: "):
        return (path / ".git" / value[5:]).read_text(encoding="utf-8").strip()
    return value


if __name__ == "__main__":
    main()
