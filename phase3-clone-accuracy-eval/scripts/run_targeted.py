#!/usr/bin/env python3
"""Run the Phase 2 limitation probes through all three front ends."""

from __future__ import annotations

import csv
import shutil
import subprocess
from pathlib import Path

from run_eval import parse_report, setup_runtime


CASES = [
    ("utf8-python", "python3", "py"),
    ("csharp-duplicate", "csharp", "cs"),
    ("php-duplicate", "php", "php"),
    ("csharp-type-builtin", "csharp", "cs"),
]


def main() -> None:
    repo = Path(".").resolve()
    root = repo / "phase3-clone-accuracy-eval"
    runtime = setup_runtime(repo, root, repo / "build/libs/CCFinderSW-1.0.jar")
    output = root / "targeted-results"
    if output.exists():
        shutil.rmtree(output)
    output.mkdir()
    rows = []
    for case, language, extension in CASES:
        case_dir = root / "targeted" / case
        for mode in ("normal", "antlr", "tree-sitter"):
            prefix = output / f"{case}-{mode}"
            command = [
                "java", f"-Dccfindersw.repo.dir={runtime}", "-jar",
                str(runtime / "lib/CCFinderSW-1.0.jar"), "D",
                "-d", str(case_dir), "-l", language,
            ]
            if mode == "antlr":
                command += ["-antlr", extension]
            elif mode == "tree-sitter":
                command += ["-ts", extension]
            command += ["-t", "50", "-w", "2", "-tks", "12",
                        "-ccfsw", "pair", "-o", str(prefix)]
            completed = subprocess.run(command, cwd=runtime, text=True,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            (output / f"{case}-{mode}.log").write_text(completed.stdout, encoding="utf-8")
            report = Path(str(prefix) + "_ccfsw.txt")
            pair_count = 0
            if completed.returncode == 0 and report.exists():
                _, pairs = parse_report(report)
                pair_count = len(pairs)
            prep_dir = case_dir / ".ccfxprepdir"
            if prep_dir.exists():
                destination = output / "prep" / case / mode
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(prep_dir, destination)
                shutil.rmtree(prep_dir)
            rows.append({
                "case": case, "language": language, "mode": mode,
                "status": "ok" if completed.returncode == 0 else "execution_error",
                "pair_count": str(pair_count),
                "detected": "1" if pair_count else "0",
            })
    with (output / "summary.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
