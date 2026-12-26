"""Check the large checkpoint fixture and alternate full-world clear measurements."""

import argparse
import csv
from pathlib import Path
from statistics import median
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--becs", type=Path, required=True)
    parser.add_argument("--rounds", type=int, default=6)
    args = parser.parse_args()
    if not 1 <= args.rounds <= 100:
        parser.error("require 1 to 100 rounds")
    programs = [("before", args.baseline.resolve(strict=True)), ("after", args.becs.resolve(strict=True))]
    values = {label: [] for label, _ in programs}
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(("round", "program", "edges", "bytes", "sum", "clear_ns"))
    for i in range(args.rounds):
        for label, cmd in (programs if i % 2 == 0 else reversed(programs)):
            fields = list(map(int, subprocess.check_output([cmd]).split()))
            if fields[:-1] != [1_000_000, 44_000_088, 500_000_500_000] or fields[-1] < 0:
                raise ValueError(f"Incorrect scale result for {label}: {fields}")
            values[label].append(fields[-1] / 1e6)
            out.writerow((i + 1, label, *fields))
    for label, times in values.items():
        print(f"{label} median {median(times):.3f} ms", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
