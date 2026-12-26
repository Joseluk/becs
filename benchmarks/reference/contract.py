"""Check every entity and pair after each group of edits in two ECS implementations."""

import argparse
from pathlib import Path
import subprocess
import sys

import run


def trace():
    state = 5831

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % limit

    a, b = [0] * 32, [0] * 32
    pairs = set()
    for frame in range(64):
        for _ in range(64):
            i = draw(32)
            j = (i + 1 + draw(31)) % 32
            op, value = draw(8), 1 + draw(1_000_000)
            if op == 0:
                a[i] = b[i] = 0
                pairs = {edge for edge in pairs if i not in edge}
            elif op <= 2:
                a[i] = value
            elif op == 3:
                b[i] = value
            elif op == 4:
                a[i] = 0
            elif op == 5:
                b[i] = 0
            elif op == 6:
                pairs.add((i, j))
            else:
                pairs.discard((i, j))
        row = [frame, sum(x != 0 and y == 0 for x, y in zip(a, b))]
        for i in range(32):
            row.extend((a[i], b[i], sum(1 << dst for src, dst in pairs if src == i)))
        yield row


def verify(name, path):
    lines = subprocess.check_output([path]).splitlines()
    if len(lines) != 64:
        raise ValueError(f"{name} produced {len(lines)} frames, expected 64")
    for frame, (line, expected) in enumerate(zip(lines, trace())):
        actual = list(map(int, line.split()))
        if len(actual) != len(expected):
            raise ValueError(f"{name} frame {frame} has {len(actual)} fields, expected {len(expected)}")
        for index, (got, want) in enumerate(zip(actual, expected)):
            if got != want:
                raise ValueError(f"{name} frame {frame} field {index}: {got} != {want}")
    print(f"{name} matched 64 checkpoints for 4096 edits on 32 logical entities.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--becs", type=Path, required=True, help="compiled contract.main")
    parser.add_argument("--build", action="store_true", help="build the pinned Flecs client")
    parser.add_argument("--only-becs", action="store_true", help="compare only becs to the model")
    args = parser.parse_args()
    verify("becs", args.becs.resolve(strict=True))
    if not args.only_becs:
        if args.build:
            run.build("contract")
        verify("Flecs", run.CONTRACT)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
