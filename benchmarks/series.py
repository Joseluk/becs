"""Collect or audit a complete churn comparison using existing release binaries."""

import argparse
import csv
import os
from pathlib import Path
from statistics import median
import subprocess
import sys

import density
import probes
import report


HERE = Path(__file__).resolve().parent
PAIR = ("baseline", "becs")
EXE = ".exe" if os.name == "nt" else ""
# Fix the matrix before collecting samples. Each entry is (scene, size, ticks, rounds).
MAIN = (
    ("movement-100k", 100000, 120, 9),
    ("movement-1m", 1000000, 120, 5),
    ("fragmented", 100000, 120, 8),
    ("sparse", 100000, 120, 16),
    ("relations", 100000, 120, 16),
)
PROBE_ROUNDS = 8
EXTENDED_PASSES = {"sparse": 65536, "pairs": 65536, "changed": 4096,
                   "added": 4096, "empty": 65536, "ordered": 128}


def cases():
    for scene, n, ticks, rounds in MAIN:
        yield "", scene, n, ticks, rounds
    for scene, n, ticks, rounds in MAIN:
        yield "paired", scene, n, ticks, 8 if scene.startswith("movement") else rounds
    for folder, n, ticks in [("small", 1025, 145), ("large", 1000000, 30)]:
        for scene in ("sparse", "relations"):
            yield folder, scene, n, ticks, 8
    for scene, n, ticks, _ in reversed(MAIN[:2]):
        yield "extended", scene, n, ticks, 24


def binaries(directory):
    return {name: (directory / (name + EXE)).resolve(strict=True)
            for name in ("movement", "workloads", "probes", "density")}


def capture(path, script, *args):
    with path.open("xb") as stream:
        subprocess.run([sys.executable, HERE / script, *map(str, args)], check=True, stdout=stream)


def collect_case(folder, baseline, current, case):
    subdir, name, n, ticks, rounds = case
    output = folder / subdir / (name + ".csv")
    output.parent.mkdir(exist_ok=True)
    print(f"Collecting {output}", flush=True)
    moving = name.startswith("movement")
    binary = "movement" if moving else "workloads"
    args = [str(n), str(ticks), "--repeat", str(rounds), "--becs", current[binary]]
    if subdir in ("paired", "extended"):
        args += ["--baseline", baseline[binary]]
    if moving:
        capture(output, "reference/run.py", *args, "--csv")
    else:
        subprocess.run([sys.executable, HERE / "workloads/run.py", name, *args, "--csv", output],
                       check=True)


def collect(folder, baseline, current):
    folder.mkdir(parents=True)
    for case in cases():
        if case[0] != "extended":
            collect_case(folder, baseline, current, case)
    capture(folder / "queries.csv", "probes.py", "--rounds", PROBE_ROUNDS,
            "--baseline", baseline["probes"], "--becs", current["probes"])
    subprocess.run([sys.executable, HERE / "density.py", "--baseline", baseline["density"],
                    "--becs", current["density"], "--rounds", str(PROBE_ROUNDS),
                    "--csv", folder / "density.csv"], check=True)
    (folder / "extended").mkdir()
    with (folder / "extended" / "queries.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(report.PROBE_COLUMNS)
        for name, passes in EXTENDED_PASSES.items():
            raw = subprocess.check_output(
                [sys.executable, HERE / "probes.py", "--baseline", baseline["probes"],
                 "--becs", current["probes"], "--only", name, "--passes", str(passes),
                 "--rounds", "12"], text=True
            )
            samples = csv.reader(raw.splitlines())
            if tuple(next(samples, ())) != report.PROBE_COLUMNS:
                raise ValueError(f"{name}: unexpected query header")
            writer.writerows(samples)
    for case in cases():
        if case[0] == "extended":
            collect_case(folder, baseline, current, case)


def audit(folder):
    count = 0
    for subdir, name, n, ticks, expected_rounds in cases():
        clients = PAIR if subdir in ("paired", "extended") else report.CLIENTS
        rounds, groups = report.read_clients(folder / subdir, name, n, ticks, clients)
        if rounds != expected_rounds:
            raise ValueError(f"{subdir}/{name}: expected {expected_rounds} rounds")
        count += rounds * len(clients)
        print(f"{subdir or 'main'}/{name}   N={n} T={ticks}   {rounds} rounds   ms, median [min, max]")
        print("program    setup    edits    steps    edits + steps")
        for client, samples in groups.items():
            summary = [report.summary([v / 1e6 for v in group]) for group in zip(*samples)]
            print(f"{client:10}" + "    ".join(summary))
        if clients == PAIR:
            before, after = ([s[3] for s in groups[k]] for k in PAIR)
            wins = sum(new < old for old, new in zip(before, after))
            if median(before):
                change = 100 * (median(after) / median(before) - 1)
                print(f"Change in median time {change:+.2f}%, lower time in {wins}/{rounds} pairs")
    if report.queries(folder) != PROBE_ROUNDS:
        raise ValueError("Unexpected query round count")
    count += len(probes.DEFAULTS) * PROBE_ROUNDS * len(PAIR)
    print("Extended query checks")
    if report.queries(folder / "extended", EXTENDED_PASSES) != 12:
        raise ValueError("Unexpected extended query round count")
    count += len(EXTENDED_PASSES) * 12 * len(PAIR)
    with (folder / "density.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        if tuple(next(reader, ())) != density.HEADER:
            raise ValueError("Unexpected density header")
        rows = list(reader)
    if len(rows) != len(density.CASES) * PROBE_ROUNDS * len(PAIR) or rows[0][3:4] != ["baseline"]:
        raise ValueError("Incomplete paired density series")
    density.report(rows)
    print(f"Verified {count + len(rows)} samples.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", type=Path, help="audit a saved directory without running any clients")
    mode.add_argument("--out", type=Path, help="collect into a new directory and then audit")
    parser.add_argument("--baseline", type=Path, help="directory with the older becs binaries")
    parser.add_argument("--becs", type=Path, help="directory with the new becs binaries")
    args = parser.parse_args()
    if args.check:
        if args.baseline or args.becs:
            parser.error("--check does not take binaries")
        audit(args.check)
    else:
        if not (args.becs and args.baseline):
            parser.error("--out requires --becs and --baseline")
        collect(args.out, binaries(args.baseline), binaries(args.becs))
        audit(args.out)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
