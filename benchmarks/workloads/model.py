"""Scalar oracles and the strict, line-oriented workload protocol."""

from dataclasses import dataclass
import hashlib
from io import BytesIO
from itertools import zip_longest
import re


def sparse(i, ticks):
    # Re-evaluate the two windows. A live score stores its offset from i.
    score, stamp = int(i % 16 < 2), int(i % 9 < 2)
    for step in range(1, ticks + 1):
        score = (score or step + 1) if (i - step) % 16 < 2 else 0
        stamp = (stamp or step + 1) if (i - step) % 9 < 2 else 0
        hit = bool(score and stamp)
        if hit:
            score += step
        yield score, stamp, hit


def relations(i, ticks):
    block, lane = divmod(i, 8)
    target = (block + 7 * lane) % 64
    for t in range(ticks):
        if lane == t % 8:
            target = (block + 7 * t + 1) % 64
        if target == (13 * t + 1) % 64:
            target = None
        key = 0 if target is None else target + 1
        # Both directions must describe exactly this one function of the source.
        yield key, key, target is not None


def fragmented(i, ticks):
    hit = i % 4 == 1
    for step in range(1, ticks + 1):
        yield 1 + (step * (step + 1) // 2 if hit else 0), i % 128, hit


SCENES = {"sparse": (sparse, 144), "relations": (relations, 512), "fragmented": (fragmented, 128)}


@dataclass
class Expected:
    scene: str
    n: int
    ticks: int
    visits: int
    checksum: int
    body: bytes

    def summary(self):
        return (self.scene, self.n, self.ticks, self.visits, self.checksum,
                hashlib.sha256(self.body).hexdigest())


def model(scene, n, ticks):
    if scene not in SCENES or not (1 <= n <= 1_000_000 and 1 <= ticks <= 1000):
        raise ValueError("invalid workload parameters")
    simulate, period = SCENES[scene]
    counts, sums, final = [0] * ticks, [0] * ticks, []
    # Equivalent rows differ only in their logical index. Sum that arithmetic
    # progression exactly and still expand every individual row for comparison.
    for r in range(min(n, period)):
        copies = len(range(r, n, period))
        indices = r * copies + period * copies * (copies - 1) // 2
        for t, (a, b, hit) in enumerate(simulate(r, ticks)):
            if hit:
                counts[t] += copies
                sums[t] += (indices + copies) * a if scene == "relations" else indices + copies * a
        final.append((a, b))
    body = bytearray()
    for count, total in zip(counts, sums):
        body.extend(f"{count} {total}\n".encode("ascii"))
    for i in range(n):
        a, b = final[i % period]
        if scene != "relations" and a:
            a += i
        body.extend(f"{a} {b}\n".encode("ascii"))
    return Expected(scene, n, ticks, sum(counts), sum(sums), bytes(body))


def checked_times(raw, expected):
    header, _, body = raw.replace(b"\r\n", b"\n").partition(b"\n")
    prefix = f"{expected.scene} {expected.n} {expected.ticks} ".encode("ascii")
    if not header.startswith(prefix) or not re.fullmatch(rb"\d+ \d+ \d+", header[len(prefix):]):
        raise ValueError(f"invalid workload header {header[:120]!r}")
    times = tuple(map(int, header[len(prefix):].split()))
    if expected.scene == "fragmented" and times[1]:
        raise ValueError("unexpected fragmented edit time")
    if body != expected.body:
        lines = zip_longest(BytesIO(body), BytesIO(expected.body), fillvalue=b"")
        for index, (got, want) in enumerate(lines):
            if got != want:
                where = f"tick {index}" if index < expected.ticks else f"row {index - expected.ticks}"
                raise ValueError(f"{where}: expected {want!r}, got {got[:120]!r}")
    return times
