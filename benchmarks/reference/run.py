"""Build the optional movement references and check every sample before printing it."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
TARGET = HERE / "target"
EXE = ".exe" if os.name == "nt" else ""
CONTRACT = TARGET / ("flecs-contract" + EXE)
PROGRAMS = {
    "flecs": TARGET / ("flecs-movement" + EXE),
    "entt": TARGET / ("entt-movement" + EXE),
    "bevy": TARGET / "release" / ("bevy-movement" + EXE),
}
FLECS = "SanderMertens/flecs/6566d4b7bdc597d0b74d5e0a4104d4ae6ac49402/distr"
ENTT = "skypjack/entt/d4014c74dc3793aba95ae354d6e23a026c2796db/single_include/entt"


def fetch(source, digest):
    dest = TARGET / Path(source).name
    if dest.exists():
        data = dest.read_bytes()
    else:
        with urlopen("https://raw.githubusercontent.com/" + source, timeout=90) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch for {dest}. Check the source and local cache.")
    if not dest.exists():
        dest.write_bytes(data)


def native_command(name):
    output = CONTRACT if name == "contract" else PROGRAMS[name]
    if name in ("flecs", "contract"):
        fetch(f"{FLECS}/flecs.h", "5cb63ed919653774b50371128c6908560f90a7fdfb7ca3f7e0fe1e0e30f6a76f")
        fetch(f"{FLECS}/flecs.c", "56aad77cf5f9c958425a1fc0a5e53ef03f32f9e93f81fcb7c41bc409c2615a60")
        sources = [HERE / ("contract.c" if name == "contract" else "movement.c"), "flecs.c"]
        defines = ["FLECS_CUSTOM_BUILD", "FLECS_OS_API_IMPL", "FLECS_CACHED_QUERIES"]
        if name == "contract":
            # The negative term needs a query plan in this minimal Flecs build.
            defines.extend(["FLECS_QUERY_PLANS", "FLECS_KEEP_ASSERT"])
        msvc = ["/std:c17", *("/D" + d for d in defines)]
        posix = [os.getenv("CC", "cc"), "-std=gnu17", "-pthread", *("-D" + d for d in defines)]
        libs = ["-lm"]
    else:
        fetch(f"{ENTT}/entt.hpp", "155d4a180f76a0efd61b873e21940d782e7f5bb8dcf5fdf02a1721e452de1f63")
        sources = [HERE / "movement.cpp"]
        msvc = ["/std:c++20", "/EHsc", "/bigobj"]
        posix = [os.getenv("CXX", "c++"), "-std=c++20"]
        libs = []
    if os.name == "nt":
        return ["cl", "/nologo", "/O2", "/DNDEBUG", "/I.", *msvc, *sources,
                "/Fe:" + output.name]
    return [*posix, "-O3", "-DNDEBUG", "-I.", *sources, "-o", output, *libs]


def build(name):
    TARGET.mkdir(exist_ok=True)
    env = dict(os.environ, TMP=str(TARGET), TEMP=str(TARGET), TMPDIR=str(TARGET),
               CARGO_HOME=str(TARGET / "cargo-home"), CARGO_TARGET_DIR=str(TARGET))
    if name == "bevy":
        cmd = ["cargo", "build", "--release", "--locked", "-j", "1",
               "--manifest-path", HERE / "Cargo.toml"]
    else:
        cmd = native_command(name)
    subprocess.run(cmd, check=True, cwd=TARGET, env=env, stdout=sys.stderr)


def model(n, t):
    """Evaluate the displacement once per entity, with unbounded Python integers."""
    sx = sy = squared = 0
    for i in range(n):
        x, y = i % 1024, i % 257
        if i % 4:
            x += t * (i % 7 - 3)
            y += t * (i % 11 - 5)
        sx += x
        sy += y
        squared += x * x + y * y
    return n, t, n - (n + 3) // 4, sx, sy, squared


def checked_row(raw, expected):
    if not re.fullmatch(rb"\d+ \d+ \d+ -?\d+ -?\d+ \d+ \d+ \d+(?:\r?\n)?", raw):
        raise ValueError(f"invalid movement output {raw[:200]!r}")
    actual = tuple(map(int, raw.split()[:6]))
    if actual != expected:
        raise ValueError(f"expected {expected}, got {actual}")
    return raw.decode("ascii").rstrip("\r\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n", type=int, nargs="?", default=100_000)
    parser.add_argument("t", type=int, nargs="?", default=120)
    parser.add_argument("--repeat", type=int, default=3, help="fresh processes per program (default 3)")
    parser.add_argument("--build", action="store_true", help="fetch, verify and build references first")
    parser.add_argument("--becs", type=Path, help="also check this existing becs executable")
    parser.add_argument("--baseline", type=Path, help="compare two becs binaries in alternating order")
    parser.add_argument("--only", choices=[*PROGRAMS, "becs"], help="select one program")
    parser.add_argument("--csv", action="store_true", help="prefix checked rows with round and name")
    args = parser.parse_args()
    if not (1 <= args.n <= 1_000_000 and 1 <= args.t <= 10_000 and args.repeat > 0):
        parser.error("require 1 <= N <= 1000000, 1 <= T <= 10000 and positive --repeat")
    if args.only == "becs" and not args.becs:
        parser.error("--only becs requires --becs PATH")
    if args.baseline and (not args.becs or args.only or args.build):
        parser.error("--baseline requires --becs and cannot be combined with --build or --only")

    programs = PROGRAMS.copy()
    if args.becs:
        programs["becs"] = args.becs.resolve(strict=True)
    if args.baseline:
        programs = {"baseline": args.baseline.resolve(strict=True), "becs": programs["becs"]}
    if args.only:
        programs = {args.only: programs[args.only]}
    for name, path in programs.items():
        if args.build and name != "becs":
            build(name)
        if not path.is_file():
            parser.error(f"missing executable {path}. Build references with --build.")

    expected = model(args.n, args.t)
    if args.csv:
        print("round,program,n,ticks,matched,sum_x,sum_y,sum_squared_xy,build_ns,step_ns")
    for sample in range(1, args.repeat + 1):
        order = list(programs.items())
        if args.baseline and sample % 2 == 0:
            order.reverse()
        for name, path in order:
            print(f"{sample}/{args.repeat} {name}", file=sys.stderr, flush=True)
            raw = subprocess.check_output([path, str(args.n), str(args.t)])
            row = checked_row(raw, expected)
            print(f"{sample},{name}," + row.replace(" ", ",") if args.csv else row, flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
