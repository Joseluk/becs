# Movement references

These are independent clients of Flecs, EnTT and Bevy ECS. They run the same
movement scene and check its result. The programs are optional and separate
from the Blood build and CI.

The [local measurements](../results/README.md) include all checked rows,
the machine and toolchain details and a script to recompute the summaries.

## Run from the repository root

Use Python 3.9 or later, a C17 and C++20 toolchain, and stable Rust with Cargo
(tested with Rust 1.99.1). On Windows use an x64 Native Tools prompt for Visual
Studio with the Windows SDK. On Linux the runner uses `cc` and `c++`, or the
executables named by `CC` and `CXX`.

```sh
python benchmarks/reference/run.py --build
python benchmarks/reference/test_reference.py
python benchmarks/reference/run.py 1025 7 --repeat 2
```

`--build` fetches missing dependencies, checks them and builds the selected
references in sequence before running them. The first build needs internet
access. It uses MSVC `/O2` or `-O3` with `NDEBUG`, and Cargo
`--release --locked -j 1`. Build products, downloaded sources and the Cargo
cache live in this directory's ignored `target/`. Remove that directory for
a clean build. Without `--build`, the runner uses existing binaries. Rebuild
after changing the clients or pins.

Pass the path to a separately built becs executable to include it last in
each round, or select just one program. The runner never builds becs.
Use `target/becs-movement.exe` on Windows. Set the environment variable
`BECS_MOVEMENT` to that path to include it in the protocol tests as well.

```sh
blood build movement.main --release -o target/becs-movement
python benchmarks/reference/run.py --becs target/becs-movement
python benchmarks/reference/run.py 5 2 --only becs --becs target/becs-movement
python benchmarks/reference/run.py --only flecs --build --repeat 1
python benchmarks/reference/run.py --becs target/becs-movement --csv --repeat 5
```

By default the runner starts three rounds of fresh processes, one at a time
in Flecs, EnTT, Bevy order, with 100000 entities and 120 passes. It writes
the round and name to stderr and the checked raw rows to stdout in that order.
With `--csv` the output includes a header, round numbers and program names.
Use `--baseline path/to/older --becs path/to/newer --repeat 9 --csv` to
compare two already built versions. This mode skips the external clients and
alternates which binary runs first. It checks every sample against the same
model before printing it.
The Python model computes each final position directly from its initial value
and total displacement. A malformed row, wrong count or sum, negative time or
failed process stops the run. The tests cover the limits of each argument
separately, incomplete groups, coordinate wraparound and invalid inputs.

## Protocol

Each executable takes decimal arguments `N T`, with `1 <= N <= 1000000` and
`1 <= T <= 10000`. It prints one line of space-separated integers without a
header, in this order.

```text
N T matched_per_tick sum_x sum_y sum_squared_xy build_ns step_ns
```

- Build starts before world creation and ends after spawning and setting up
  the movement query. Entity index `i` runs from zero through `N - 1`. Every
  entity has position `(i % 1024, i % 257)`. Only those with `i % 4 != 0` have
  velocity `(i % 7 - 3, i % 11 - 5)`.
- Step covers all `T` single-thread passes, including the first. Each pass
  adds velocity to position with signed 32-bit coordinates. Both durations
  use a monotonic clock and are totals in nanoseconds.
- After timing, each client counts actual movement matches and checks that
  it visited `N` positions. Sums include stationary entities. Coordinates
  widen to signed 64 bits before computing `x*x + y*y`. Validation, printing
  and teardown are outside the measured intervals.

## Shared behavior with Flecs

The [Flecs client](contract.c), [becs client](../../examples/contract/main.blood)
and [Python model](contract.py) replay 4096 edits on 32 logical entities.
Every 64 edits the checker compares every component, all directed links and
the number of matches for A without B. Both clients also verify that deletion
followed by creation leaves the former handle dead. The sequence includes
overwrites, repeated removals, additions and removals of relationships, and
cleanup when either endpoint disappears. A is a table component in both.
B uses sparse storage in becs. Compare the behavior without assuming identical
numeric handles or row order.

The structural client enables `FLECS_QUERY_PLANS` for the negative query term
and keeps assertions on. The timed movement client has only positive terms.

```sh
blood build contract.main --release -o target/becs-contract
python benchmarks/reference/contract.py --becs target/becs-contract --build
```

Use `--only-becs` in place of `--build` for the offline check. On Windows,
append `.exe` to the becs path. This intentionally covers only the shared
subset of operations, independently of the timed scene.

## Differences and sources

The clients use each library's usual storage and iteration order. There is
no scheduler, renderer, explicit warmup or subtraction of overhead. Lazy
work on the first pass counts toward step time. Keep the raw samples with
the exact command, compiler versions, build flags, OS, CPU and machine load
when reproducing a run.

- [Flecs 4.2.0](https://github.com/SanderMertens/flecs/tree/6566d4b7bdc597d0b74d5e0a4104d4ae6ac49402/distr)
  ([MIT](https://github.com/SanderMertens/flecs/blob/6566d4b7bdc597d0b74d5e0a4104d4ae6ac49402/LICENSE))
  matches `FLECS_REVISION` in [lib.blood](../../pkg/becs/lib.blood). The C
  client builds the core with the OS implementation, inserts component
  values together and iterates a fully cached query in table batches.
- [EnTT 3.15.0](https://github.com/skypjack/entt/tree/d4014c74dc3793aba95ae354d6e23a026c2796db/single_include/entt)
  ([MIT](https://github.com/skypjack/entt/blob/d4014c74dc3793aba95ae354d6e23a026c2796db/LICENSE))
  uses a C++ registry, separate component insertions and a two-component
  sparse set view.
- [bevy_ecs 0.18.1](https://docs.rs/crate/bevy_ecs/0.18.1)
  ([MIT](https://github.com/bevyengine/bevy/blob/v0.18.1/LICENSE-MIT) or
  [Apache 2.0](https://github.com/bevyengine/bevy/blob/v0.18.1/LICENSE-APACHE))
  uses Rust bundles and a reusable query state with normal change tracking.
  Only the `std` feature is requested, with default features disabled.
- [becs](../../examples/movement/scene.blood) uses Blood release mode, packed
  signed coordinate pairs in 64-bit columns and a cached query. Each callback
  borrows up to 1024 positions exclusively and reads the matching velocities.

[run.py](run.py) pins the C and C++ files by commit and checks their SHA-256
on each build, including cache hits. [Cargo.lock](Cargo.lock) records the
Rust dependency versions and registry checksums. No upstream implementation
or tests are stored in the repository.
