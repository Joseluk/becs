"""Validate checked movement CSV files and print medians and ranges in milliseconds."""

from collections import defaultdict
import csv
from pathlib import Path
from statistics import median
import sys

import run


def summarize(path):
    groups = defaultdict(dict)
    scene = expected = None
    with path.open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            n, ticks = int(row["n"]), int(row["ticks"])
            if not (1 <= n <= 1_000_000 and 1 <= ticks <= 10_000):
                raise ValueError(f"{path}: invalid scene parameters")
            if scene is None:
                scene, expected = (n, ticks), run.model(n, ticks)
            if scene != (n, ticks):
                raise ValueError(f"{path}: mixed scene parameters")
            names = ("n", "ticks", "matched", "sum_x", "sum_y", "sum_squared_xy", "build_ns", "step_ns")
            run.checked_row(" ".join(row[key] for key in names).encode("ascii"), expected)
            program, index = row["program"], int(row["round"])
            if not program or index < 1 or index in groups[program]:
                raise ValueError(f"{path}: invalid or duplicate program and round")
            groups[program][index] = int(row["build_ns"]), int(row["step_ns"])
    if not groups:
        raise ValueError(f"{path}: no samples")
    count = max(map(len, groups.values()))
    print(f"{path.name}  N={scene[0]}  T={scene[1]}  rounds={count}")
    print("program    build median [min, max]    step median [min, max] (ms)")
    for name, rounds in groups.items():
        if sorted(rounds) != list(range(1, count + 1)):
            raise ValueError(f"{path}: missing rounds for {name}")
        fields = []
        for column in zip(*rounds.values()):
            ms = [ns / 1_000_000 for ns in column]
            fields.append(f"{median(ms):.3f} [{min(ms):.3f}, {max(ms):.3f}]")
        print(f"{name:<10} " + "    ".join(fields))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python benchmarks/reference/summarize.py PATH.csv [PATH.csv ...]")
    try:
        for arg in sys.argv[1:]:
            summarize(Path(arg))
    except (OSError, KeyError, TypeError, ValueError) as error:
        sys.exit(str(error))
