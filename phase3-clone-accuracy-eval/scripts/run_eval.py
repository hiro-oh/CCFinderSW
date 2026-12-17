#!/usr/bin/env python3
"""Run normal, ANTLR and tree-sitter CCFinderSW modes per mutant case."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


MODES = ("normal", "antlr", "tree-sitter")
SUBSUME_TOLERANCE = 0.15


@dataclass(frozen=True)
class FragmentRange:
    path: str
    start: int
    end: int


@dataclass(frozen=True)
class Pair:
    first: FragmentRange
    second: FragmentRange


def setup_runtime(repo: Path, root: Path, jar: Path) -> Path:
    runtime = root / "runtime"
    if runtime.exists():
        shutil.rmtree(runtime)
    (runtime / "lib").mkdir(parents=True)
    (runtime / "dist" / "comment").mkdir(parents=True)
    (runtime / "dist" / "reserved").mkdir(parents=True)
    (runtime / "dist" / "grammarsv4").mkdir(parents=True)
    shutil.copy2(jar, runtime / "lib" / jar.name)
    for language in ("c", "python", "csharp", "php"):
        shutil.copy2(repo / "src/main/dist/comment" / f"{language}_comment.txt",
                     runtime / "dist/comment" / f"{language}_comment.txt")
        shutil.copy2(repo / "src/main/dist/reserved" / f"{language}_reserved.txt",
                     runtime / "dist/reserved" / f"{language}_reserved.txt")
    shutil.copy2(runtime / "dist/comment/python_comment.txt", runtime / "dist/comment/python3_comment.txt")
    shutil.copy2(runtime / "dist/reserved/python_reserved.txt", runtime / "dist/reserved/python3_reserved.txt")
    os.symlink(repo / "src/main/dist/grammarsv4/c", runtime / "dist/grammarsv4/c")
    os.symlink(repo / "src/main/dist/grammarsv4/python3", runtime / "dist/grammarsv4/python3")
    os.symlink(repo / "src/main/dist/grammarsv4/csharp", runtime / "dist/grammarsv4/csharp")
    os.symlink(repo / "src/main/dist/grammarsv4/php", runtime / "dist/grammarsv4/php")
    os.symlink(repo / "treesitter-grammars", runtime / "treesitter-grammars")
    os.symlink(repo / "treesitter-queries", runtime / "treesitter-queries")
    config = json.loads((repo / "treesitter-config.json").read_text(encoding="utf-8"))
    (runtime / "treesitter-config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return runtime


def parse_report(path: Path) -> tuple[dict[int, str], list[Pair]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    files: dict[int, str] = {}
    in_sources = False
    for line in lines:
        if line == "#source_files":
            in_sources = True
            continue
        if line.startswith("#clone_"):
            in_sources = False
        if in_sources and re.match(r"^\d+\t", line):
            fields = line.split("\t", 3)
            files[int(fields[0])] = str(Path(fields[3]).resolve())
    pairs: list[Pair] = []
    index = 0
    range_re = re.compile(r"^\s*(\d+):(\d+),(\d+) - (\d+),(\d+)$")
    while index < len(lines):
        if lines[index].startswith("cloneID:") and index + 2 < len(lines):
            parsed = []
            for candidate in lines[index + 1:index + 3]:
                match = range_re.match(candidate)
                if match:
                    file_id, start, _start_col, end, _end_col = map(int, match.groups())
                    parsed.append(FragmentRange(files[file_id], start, end))
            if len(parsed) == 2:
                pairs.append(Pair(parsed[0], parsed[1]))
            index += 3
        else:
            index += 1
    unique: dict[tuple, Pair] = {}
    for pair in pairs:
        fragments = sorted((pair.first, pair.second), key=lambda item: (item.path, item.start, item.end))
        key = tuple((item.path, item.start, item.end) for item in fragments)
        unique[key] = Pair(fragments[0], fragments[1])
    return files, list(unique.values())


def subsumes(fragment: FragmentRange, reference_lines: int) -> bool:
    tolerance = math.floor(reference_lines * SUBSUME_TOLERANCE)
    # CCFSW pair output can represent an end-exclusive final line as n+1.
    end = min(fragment.end, reference_lines)
    return fragment.start - tolerance <= 1 and end + tolerance >= reference_lines


def run_mode(row: dict[str, str], mode: str, root: Path, runtime: Path,
             results: Path, timeout: int) -> tuple[dict[str, str], list[dict[str, str]]]:
    case_dir = root / row["case_dir"]
    extension = "c" if row["language"] == "c" else "py"
    output_dir = results / "raw" / row["language"] / row["granularity"] / row["operator"] / row["case_id"]
    output_dir.mkdir(parents=True, exist_ok=True)
    output_prefix = output_dir / mode
    command = [
        "java", f"-Dccfindersw.repo.dir={runtime}", "-jar", str(runtime / "lib/CCFinderSW-1.0.jar"),
        "D", "-d", str(case_dir), "-l", row["language"], "-t", "50", "-w", "2",
        "-tks", "12", "-ccfsw", "pair", "-o", str(output_prefix),
    ]
    if mode == "antlr":
        command[command.index("-t"):command.index("-t")] = ["-antlr", extension]
    elif mode == "tree-sitter":
        command[command.index("-t"):command.index("-t")] = ["-ts", extension]
    started = time.monotonic()
    status = "ok"
    console = ""
    exit_code: Optional[int] = None
    try:
        environment = os.environ.copy()
        cache_dir = output_dir / f"{mode}.xdg-cache"
        if mode == "tree-sitter":
            # tree-sitter 0.26 uses a shared parser-build lock.  Give each case
            # its own cache so concurrent, independent benchmark runs do not
            # fail because another case temporarily owns that lock.
            environment["XDG_CACHE_HOME"] = str(cache_dir)
        completed = subprocess.run(command, cwd=runtime, text=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, timeout=timeout, env=environment)
        exit_code = completed.returncode
        console = completed.stdout
        if exit_code != 0:
            status = "execution_error"
    except subprocess.TimeoutExpired as error:
        status = "timeout"
        console = (error.stdout or "") + "\nTIMEOUT\n"
    elapsed = time.monotonic() - started
    if mode == "tree-sitter" and cache_dir.exists():
        shutil.rmtree(cache_dir)
    report = Path(str(output_prefix) + "_ccfsw.txt")
    pairs: list[Pair] = []
    if status == "ok" and report.exists():
        try:
            _files, pairs = parse_report(report)
        except Exception as error:  # preserve a malformed report as an execution failure
            status = "parse_error"
            console += f"\nREPORT PARSE ERROR: {error!r}\n"
    elif status == "ok":
        status = "missing_report"
    if status != "ok":
        (output_dir / f"{mode}.failure.log").write_text(console, encoding="utf-8", errors="replace")
    if report.exists():
        report.unlink()

    original_name = "original.c" if extension == "c" else "original.py"
    mutant_name = "mutant.c" if extension == "c" else "mutant.py"
    original = str((case_dir / original_name).resolve())
    mutant = str((case_dir / mutant_name).resolve())
    original_lines = int(row["original_lines"])
    mutant_lines = int(row["mutant_lines"])
    intended = []
    relevant = []
    reviews: list[dict[str, str]] = []
    for pair in pairs:
        paths = {pair.first.path, pair.second.path}
        if original in paths or mutant in paths:
            relevant.append(pair)
        if paths == {original, mutant}:
            intended.append(pair)
        elif original in paths or mutant in paths:
            reviews.append({
                "case_id": row["case_id"], "mode": mode,
                "first": format_fragment(pair.first, case_dir),
                "second": format_fragment(pair.second, case_dir),
                "initial_classification": "false_positive_pending_manual_review",
            })
    detected = False
    for pair in intended:
        by_path = {pair.first.path: pair.first, pair.second.path: pair.second}
        if subsumes(by_path[original], original_lines) and subsumes(by_path[mutant], mutant_lines):
            detected = True
            break
    tp_reports = len(intended)
    fp_reports = len(relevant) - tp_reports
    summary = dict(row)
    summary.update({
        "mode": mode,
        "status": status,
        "exit_code": "" if exit_code is None else str(exit_code),
        "elapsed_seconds": f"{elapsed:.3f}",
        "reported_pairs": str(len(pairs)),
        "relevant_pairs": str(len(relevant)),
        "tp_reports_initial": str(tp_reports),
        "fp_reports_initial": str(fp_reports),
        "detected": "1" if detected and status == "ok" else "0",
        "command": " ".join(command),
        "failure_excerpt": failure_excerpt(console) if status != "ok" else "",
    })
    return summary, reviews


def format_fragment(fragment: FragmentRange, case_dir: Path) -> str:
    try:
        name = str(Path(fragment.path).relative_to(case_dir))
    except ValueError:
        name = fragment.path
    return f"{name}:{fragment.start}-{fragment.end}"


def failure_excerpt(console: str) -> str:
    matches = [line.strip() for line in console.splitlines()
               if "Exception" in line or "Caused by:" in line or "Error" in line or "failed" in line]
    return " | ".join(matches[-3:])[:1000]


def run_case(row: dict[str, str], root: Path, runtime: Path, results: Path,
             timeout: int) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    summaries = []
    reviews = []
    for mode in MODES:
        summary, mode_reviews = run_mode(row, mode, root, runtime, results, timeout)
        summaries.append(summary)
        reviews.extend(mode_reviews)
    return summaries, reviews


def aggregate(run_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    groups: dict[tuple[str, str, str, str], list[dict[str, str]]] = {}
    for row in run_rows:
        for type_value in (row["clone_type"], "all"):
            key = (row["language"], row["granularity"], type_value, row["mode"])
            groups.setdefault(key, []).append(row)
    output = []
    for (language, granularity, clone_type, mode), values in sorted(groups.items()):
        total = len(values)
        successful = sum(value["status"] == "ok" for value in values)
        detected = sum(int(value["detected"]) for value in values)
        conditional_denominator = successful
        tp = sum(int(value["tp_reports_initial"]) for value in values if value["status"] == "ok")
        fp = sum(int(value["fp_reports_initial"]) for value in values if value["status"] == "ok")
        output.append({
            "language": language,
            "granularity": granularity,
            "clone_type": clone_type,
            "mode": mode,
            "cases": str(total),
            "successful_runs": str(successful),
            "execution_failures": str(total - successful),
            "detected_cases": str(detected),
            "recall_end_to_end": ratio(detected, total),
            "recall_successful_runs": ratio(detected, conditional_denominator),
            "tp_reports_initial": str(tp),
            "fp_reports_initial": str(fp),
            "precision_initial": ratio(tp, tp + fp),
        })
    return output


def ratio(numerator: int, denominator: int) -> str:
    return "NA" if denominator == 0 else f"{numerator / denominator:.6f}"


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: Optional[list[str]] = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows and fieldnames is None:
        path.write_text("", encoding="utf-8")
        return
    names = fieldnames or list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=names)
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    parser.add_argument("--root", default="phase3-clone-accuracy-eval")
    parser.add_argument("--jar", default="build/libs/CCFinderSW-1.0.jar")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    root = Path(args.root).resolve()
    jar = (repo / args.jar).resolve()
    results = root / "results"
    if results.exists():
        shutil.rmtree(results)
    results.mkdir(parents=True)
    runtime = setup_runtime(repo, root, jar)
    with (root / "manifest.csv").open(encoding="utf-8", newline="") as handle:
        manifest = list(csv.DictReader(handle))
    if args.limit is not None:
        manifest = manifest[:args.limit]
    run_rows: list[dict[str, str]] = []
    reviews: list[dict[str, str]] = []
    completed_cases = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(run_case, row, root, runtime, results, args.timeout): row
                   for row in manifest}
        for future in as_completed(futures):
            summaries, case_reviews = future.result()
            run_rows.extend(summaries)
            reviews.extend(case_reviews)
            completed_cases += 1
            if completed_cases % 20 == 0 or completed_cases == len(manifest):
                errors = sum(row["status"] != "ok" for row in run_rows)
                print(f"completed cases {completed_cases}/{len(manifest)}; mode failures={errors}", flush=True)
    run_rows.sort(key=lambda row: (row["language"], row["granularity"], row["operator"], row["case_id"], row["mode"]))
    reviews.sort(key=lambda row: (row["case_id"], row["mode"], row["first"], row["second"]))
    write_csv(results / "runs.csv", run_rows)
    write_csv(results / "manual-review.csv", reviews,
              ["case_id", "mode", "first", "second", "initial_classification"])
    aggregate_rows = aggregate(run_rows)
    write_csv(results / "summary.csv", aggregate_rows)
    environment = {
        "date": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": platform.platform(),
        "java": subprocess.run(["java", "-version"], text=True, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT).stdout.splitlines()[0],
        "tree_sitter": subprocess.run(["tree-sitter", "--version"], text=True,
                                      stdout=subprocess.PIPE).stdout.strip(),
        "python": sys.version,
        "jar": str(jar),
        "jar_sha256": sha256(jar),
        "git_head": subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True,
                                   stdout=subprocess.PIPE, check=True).stdout.strip(),
        "parameters": {"threshold": 50, "tks": 12, "range": 2,
                       "subsume_tolerance": SUBSUME_TOLERANCE},
        "case_count": len(manifest),
        "mode_run_count": len(run_rows),
    }
    (results / "environment.json").write_text(json.dumps(environment, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(environment, indent=2))


if __name__ == "__main__":
    main()
