"""Check one workload against its scalar oracle, then emit the raw CSV samples."""

import argparse
import csv
from pathlib import Path
import re
import subprocess
import sys

from build import PROGRAMS, build
from model import SCENES, checked_times, model


COLUMNS = ("round", "program", "scene", "n", "ticks", "visits", "checksum",
           "trace_sha256", "setup_ns", "edit_ns", "step_ns")


def decimal(text):
    if not re.fullmatch("[0-9]+", text):
        raise argparse.ArgumentTypeError("expected unsigned decimal digits")
    return int(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("scene", choices=SCENES)
    parser.add_argument("n", type=decimal, help="1..1000000 sources or entities")
    parser.add_argument("ticks", type=decimal, help="1..1000 ticks")
    parser.add_argument("--repeat", type=decimal, required=True, help="1..100 fresh processes per client")
    parser.add_argument("--build", action="store_true", help="build selected external clients first")
    parser.add_argument("--becs", type=Path, help="include this prebuilt workloads.main")
    parser.add_argument("--baseline", type=Path, help="pair another binary with --becs")
    parser.add_argument("--only", choices=[*PROGRAMS, "becs"], help="select one client")
    parser.add_argument("--csv", type=Path, help="create a new CSV file instead of writing to stdout")
    args = parser.parse_args()
    if not (1 <= args.n <= 1_000_000 and 1 <= args.ticks <= 1000 and 1 <= args.repeat <= 100):
        parser.error("require 1 <= N <= 1000000, 1 <= T <= 1000 and 1 <= repeat <= 100")
    if args.only == "becs" and not args.becs:
        parser.error("--only becs requires --becs")
    if args.baseline and (not args.becs or args.only or args.build):
        parser.error("--baseline requires --becs and excludes --only and --build")
    if args.csv and args.csv.exists():
        parser.error(f"output already exists: {args.csv}")

    programs = PROGRAMS.copy()
    if args.becs:
        programs["becs"] = args.becs.resolve(strict=True)
    if args.baseline:
        programs = {"baseline": args.baseline.resolve(strict=True), "becs": programs["becs"]}
    if args.only:
        programs = {args.only: programs[args.only]}
    for name, path in programs.items():
        if args.build and name in PROGRAMS:
            build(name)
        if not path.is_file():
            parser.error(f"missing executable {path}. Build references with --build.")

    expected = model(args.scene, args.n, args.ticks)
    summary = expected.summary()
    rows = [COLUMNS]
    order = list(programs.items())
    for sample in range(1, args.repeat + 1):
        for name, path in order:
            print(f"{sample}/{args.repeat} {name} {args.scene}", file=sys.stderr, flush=True)
            raw = subprocess.check_output([path, args.scene, str(args.n), str(args.ticks)])
            rows.append((sample, name, *summary, *checked_times(raw, expected)))
        order = order[1:] + order[:1]
    if args.csv:
        with args.csv.open("x", encoding="utf-8", newline="") as out:
            csv.writer(out, lineterminator="\n").writerows(rows)
    else:
        csv.writer(sys.stdout, lineterminator="\n").writerows(rows)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
