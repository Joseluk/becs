"""Run checked query workloads against one or two becs executables."""

import argparse
import csv
from pathlib import Path
import re
from statistics import median
import subprocess
import sys


DEFAULTS = {"changed": 64, "added": 64, "sparse": 64, "pairs": 64, "ordered": 16, "empty": 4096}


def expected(name, n, passes):
    if name in ("changed", "added"):
        return passes, passes * (passes + 1) // 2
    if name == "ordered":
        return n * passes, sum(1 + step * 7919 % n for step in range(passes))
    base, sign = (n, -1) if name == "empty" else ((n + 127) // 128, 1)
    changes = (passes + 1) // 2
    # Extra member on passes 1, 3, 5, ... gives the sum of the first odd numbers.
    return base * passes + sign * changes, base * passes * (passes + 1) // 2 + sign * changes**2


def checked(binary, name, n, passes):
    data = subprocess.check_output([binary, name, str(n), str(passes)])
    if not re.fullmatch(rb"(?:[0-9]+ ){4}[0-9]+\r?\n", data):
        raise ValueError(f"{name}: malformed output {data[:160]!r}")
    fields = tuple(map(int, data.split()))
    model = (n, passes, *expected(name, n, passes))
    if fields[:-1] != model:
        raise ValueError(f"{name}: got {fields[:-1]}, expected {model}")
    return fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--becs", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--only", choices=DEFAULTS)
    parser.add_argument("--entities", type=int, default=131072)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--passes", type=int)
    args = parser.parse_args()
    if not 256 <= args.entities <= 1_048_576 or args.rounds < 1:
        parser.error("require 256 to 1048576 entities and positive rounds")
    if args.passes is not None and not 1 <= args.passes <= 100_000:
        parser.error("require 1 to 100000 passes")
    programs = [("becs", args.becs.resolve(strict=True))]
    if args.baseline:
        programs.insert(0, ("baseline", args.baseline.resolve(strict=True)))
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(("probe", "round", "program", "n", "passes", "visits", "sum", "elapsed_ns"))
    for name in [args.only] if args.only else DEFAULTS:
        samples = {program: [] for program, _ in programs}
        for step in range(args.rounds):
            for program, binary in (programs if step % 2 == 0 else reversed(programs)):
                fields = checked(binary, name, args.entities, args.passes or DEFAULTS[name])
                out.writerow((name, step + 1, program, *fields))
                sys.stdout.flush()
                samples[program].append(fields[-1] / fields[1])
        for program, ns in samples.items():
            print(f"{name:<8} {program:<8} {median(ns) / 1000:.3f} us/pass (median)", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.CalledProcessError, OSError) as exc:
        sys.exit(str(exc))
