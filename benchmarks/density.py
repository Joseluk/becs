"""Compare two becs builds at fixed sparse periods and incoming edge counts."""

import argparse
import csv
from functools import lru_cache
from pathlib import Path
import re
from statistics import median
import subprocess
import sys


N = 65536
TICKS = 64
CASES = [("sparse", n) for n in (4, 16, 64, 256, 1024)]
CASES += [("links", n) for n in (8, 32, 64, 128, 1024)]
FIELDS = ("visits", "sum", "setup_ns", "edit_ns", "step_ns", "setup_bytes",
          "run_bytes", "run_allocs", "peak_rss")
HEADER = ("scene", "scale", "round", "program", *FIELDS)


@lru_cache(maxsize=None)
def expected(scene, scale):
    # Re-evaluate the logical window on one representative per residue.
    # All other matching indices form an arithmetic progression.
    if scene == "sparse":
        visits = total = 0
        for i in range(0, 3 * scale, 3):
            copies = len(range(i, N, 3 * scale))
            indices = i * copies + 3 * scale * copies * (copies - 1) // 2
            score = 1 if i % scale < 2 else 0
            for tick in range(1, TICKS + 1):
                if (i - tick) % scale >= 2:
                    score = 0
                    continue
                score = (score or 1) + tick
                visits += copies
                total += copies * score + indices
        return visits, total

    # Store only one target per source. Moving a lane advances its old
    # target by one. The model never builds a reverse index.
    targets = N // scale
    to = [(i // 8 + i % 8) % targets for i in range(N)]
    weight = sum((i + 1) * (t + 1) for i, t in enumerate(to))
    total = 0
    for tick in range(TICKS):
        for i in range(tick % 8, N, 8):
            old = to[i]
            to[i] = (old + 1) % targets
            weight += (i + 1) * (to[i] - old)
        total += weight
    return N * TICKS, total


def checked(fields, scene, scale):
    if len(fields) != len(FIELDS) or any(not re.fullmatch(r"[0-9]+", f) for f in fields):
        raise ValueError(f"{scene} {scale}: expected {len(FIELDS)} unsigned decimal fields")
    values = tuple(map(int, fields))
    if values[:2] != expected(scene, scale):
        raise ValueError(f"{scene} {scale}: expected {expected(scene, scale)}, got {values[:2]}")
    return values


def run(programs, rounds):
    rows = []
    for scene, scale in CASES:
        for i in range(rounds):
            for name in (programs if i % 2 == 0 else reversed(programs)):
                raw = subprocess.check_output([programs[name], scene, str(scale)], text=True)
                values = checked(raw.split(), scene, scale)
                rows.append((scene, str(scale), str(i + 1), name, *map(str, values)))
    return rows


def report(rows):
    if not rows or any(len(row) != len(HEADER) for row in rows):
        raise ValueError("Missing or incomplete samples")
    order = ("baseline", "becs") if any(r[3] == "baseline" for r in rows) else ("becs",)
    rounds, rest = divmod(len(rows), len(CASES) * len(order))
    if rest or not rounds:
        raise ValueError("Incomplete series")
    print(f"{N} entities or sources, {TICKS} ticks, {rounds} rounds, medians")
    print("workload    scale  program     setup   edits   steps   total   build MiB    run MiB  allocs  peak MiB")
    samples = iter(rows)
    for scene, scale in CASES:
        groups = {name: [] for name in order}
        for i in range(rounds):
            for name in (order if i % 2 == 0 else reversed(order)):
                row = next(samples)
                if tuple(row[:4]) != (scene, str(scale), str(i + 1), name):
                    raise ValueError(f"{scene} {scale}: unexpected sample order at round {i + 1}")
                _, _, setup, edit, step, build, run_bytes, allocs, peak = checked(row[4:], scene, scale)
                groups[name].append((setup, edit, step, edit + step, build, run_bytes, allocs, peak))
        for name, samples_for_name in groups.items():
            setup, edit, step, total, build, live, allocs, peak = map(median, zip(*samples_for_name))
            rss = f"{peak / 2**20:.3f}" if all(s[-1] for s in samples_for_name) else "n/a"
            print(f"{scene:10} {scale:6}  {name:8} {setup/1e6:8.3f} {edit/1e6:7.3f} "
                  f"{step/1e6:7.3f} {total/1e6:7.3f} {build/2**20:11.3f} "
                  f"{live/2**20:10.3f} {allocs:7g} {rss:>9}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", type=Path, help="verify an existing CSV without binaries")
    mode.add_argument("--becs", type=Path, help="path to the release density executable")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--rounds", type=int)
    parser.add_argument("--csv", type=Path, help="create a new CSV with the raw samples")
    args = parser.parse_args()
    if args.check:
        if args.baseline or args.csv or args.rounds is not None:
            parser.error("--check takes only a file")
        with args.check.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            if tuple(next(reader, ())) != HEADER:
                raise ValueError("Invalid density header")
            report(list(reader))
        return
    rounds = args.rounds if args.rounds is not None else 1
    if not 1 <= rounds <= 100:
        parser.error("--rounds must be between 1 and 100")
    if args.csv and args.csv.exists():
        parser.error(f"output already exists: {args.csv}")
    programs = {}
    if args.baseline:
        programs["baseline"] = args.baseline.resolve(strict=True)
    programs["becs"] = args.becs.resolve(strict=True)
    rows = run(programs, rounds)
    report(rows)
    if args.csv:
        with args.csv.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(HEADER)
            writer.writerows(rows)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
