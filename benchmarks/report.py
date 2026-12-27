"""Audit one complete run of the checked movement, mixed and query suites."""

import argparse
import csv
from pathlib import Path
from statistics import median
import sys

import probes
from reference.run import model as movement
from workloads.model import SCENES, model as workload


CLIENTS = ("flecs", "entt", "bevy", "becs")
WORKLOAD_COLUMNS = (
    "round", "program", "scene", "n", "ticks", "visits", "checksum",
    "trace_sha256", "setup_ns", "edit_ns", "step_ns",
)
MOVEMENT_COLUMNS = (
    "round", "program", "n", "ticks", "matched", "sum_x", "sum_y", "sum_squared_xy",
    "build_ns", "step_ns",
)
PROBE_COLUMNS = ("probe", "round", "program", "n", "passes", "visits", "sum", "elapsed_ns")


def read(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        table = csv.DictReader(stream)
        if tuple(table.fieldnames or ()) != columns:
            raise ValueError(f"{path}: unexpected columns")
        rows = list(table)
    if not rows or any(len(row) != len(columns) or None in row.values() for row in rows):
        raise ValueError(f"{path}: missing or incomplete samples")
    return rows


def check_order(rows, programs, rotate, label):
    if not rows or len(rows) % len(programs):
        raise ValueError(f"{label}: incomplete round")
    for i, row in enumerate(rows):
        index, pos = divmod(i, len(programs))
        if int(row["round"]) != index + 1 or row["program"] != programs[(pos + index * rotate) % len(programs)]:
            raise ValueError(f"{label}: unexpected order at row {i + 1}")
    return len(rows) // len(programs)


def timings(row, columns):
    times = tuple(int(row[c]) for c in columns)
    if min(times) < 0:
        raise ValueError("Negative duration")
    return times


def summary(values):
    return f"{median(values):.3f} [{min(values):.3f}, {max(values):.3f}]"


def read_clients(folder, name, n, ticks, programs=CLIENTS):
    moving = name.startswith("movement-")
    columns = MOVEMENT_COLUMNS if moving else WORKLOAD_COLUMNS
    rows = read(folder / f"{name}.csv", columns)
    rotate = 0 if moving and programs == CLIENTS else 1
    rounds = check_order(rows, programs, rotate, name)
    expected = movement(n, ticks) if moving else workload(name, n, ticks).summary()
    results = {client: [] for client in programs}
    for i, row in enumerate(rows):
        if moving:
            got = tuple(int(row[key]) for key in columns[2:8])
            setup, step = timings(row, columns[-2:])
            edit = 0
        else:
            got = (row["scene"], *(int(row[key]) for key in columns[3:7]), row["trace_sha256"])
            setup, edit, step = timings(row, columns[-3:])
        if got != expected or (name == "fragmented" and edit):
            raise ValueError(f"{name}: result mismatch in row {i + 1}")
        results[row["program"]].append((setup, edit, step, edit + step))
    return rounds, results


def clients(folder, name, n, ticks):
    rounds, results = read_clients(folder, name, n, ticks)
    print(f"{name}  N={n} T={ticks}  {rounds} rounds  ms, median [min, max]")
    print("program    setup    edits    steps    edits + steps")
    for program, samples in results.items():
        stats = [summary([v / 1e6 for v in group]) for group in zip(*samples)]
        print(f"{program:10}" + "    ".join(stats))


def queries(folder, passes_by_name=probes.DEFAULTS):
    rows = read(folder / "queries.csv", PROBE_COLUMNS)
    if set(row["probe"] for row in rows) != set(passes_by_name):
        raise ValueError("Missing or unexpected probes")
    print("Query probes  N=131072  microseconds per pass, median [min, max]")
    counts = set()
    for name, passes in passes_by_name.items():
        samples = [row for row in rows if row["probe"] == name]
        counts.add(check_order(samples, ("baseline", "becs"), 1, name))
        expected = (131072, passes, *probes.expected(name, 131072, passes))
        for row in samples:
            if tuple(int(row[key]) for key in PROBE_COLUMNS[3:7]) != expected:
                raise ValueError(f"{name}: result mismatch")
        for client in ("baseline", "becs"):
            times = [timings(row, ["elapsed_ns"])[0] / (passes * 1000)
                     for row in samples if row["program"] == client]
            print(f"{name:10} {client:9} {summary(times)}")
    if len(counts) != 1:
        raise ValueError("Unequal numbers of probe rounds")
    return counts.pop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    for name in SCENES:
        clients(folder, name, 100000, 120)
    clients(folder, "movement-100k", 100000, 120)
    clients(folder, "movement-1m", 1000000, 120)
    queries(folder)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError) as error:
        sys.exit(str(error))
