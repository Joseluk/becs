# ECS measurements

The [high-churn comparison](4686d02/README.md) includes two complete
series of 952 checked samples. It separates setup, edits and traversal,
varies the population and component density, and measures the memory
cost of ordered reverse links. Audit the first series offline with
`python benchmarks/series.py --check benchmarks/results/4686d02`.

## Earlier measurements

See [9106389](9106389/README.md) for all four workloads after sparse storage
and access improvements. [975b178](975b178/README.md) introduced sparse
churn, retargeting, fragmented tables and paired query probes. The original
movement series below remains available for its exact revision.

Local samples on 26 December 2026. All four programs produced the same
counts, sums and sum of squared coordinates as the independent Python
model on every run. Setup includes world creation, insertion and query
preparation. Step time covers **all 120 passes** in one thread. Validation,
output and teardown happen outside these intervals.

| Entities | Implementation | Setup median (ms) | Steps median (ms) | Steps min–max (ms) |
|---:|---|---:|---:|---:|
| 100,000 | Flecs | 13.683 | 4.955 | 4.415–6.545 |
| 100,000 | EnTT | 6.739 | 24.829 | 21.212–42.578 |
| 100,000 | Bevy ECS | 7.378 | 2.768 | 2.459–3.792 |
| 100,000 | becs | 6.841 | 1.871 | 1.501–2.531 |
| 1,000,000 | Flecs | 144.844 | 56.418 | 51.545–61.151 |
| 1,000,000 | EnTT | 49.154 | 241.552 | 231.902–315.295 |
| 1,000,000 | Bevy ECS | 54.653 | 30.799 | 28.593–35.959 |
| 1,000,000 | becs | 48.235 | 17.464 | 16.431–18.586 |

The [100k sample](movement-100k.csv) has nine rounds and the
[1M sample](movement-1m.csv) has five. There are 75,000 and 750,000
moving entities respectively. The other entities have position only.
Each number comes from a fresh process. Rounds run Flecs, EnTT, Bevy
and becs in that order. The CPU was shared with other active projects,
with no affinity, frequency control or isolated benchmark window.
Read these numbers as observations of one dense integer loop. They do
not predict the cost of structural churn, graph traversal or an entire
application. Compiler defaults, value encoding and change tracking differ.

## Environment

* Windows 11 Pro x86-64, build 26300, AMD Ryzen 7 9800X3D, 8 cores and 16 hardware threads.
* becs at `00291177174e833fce78620c718535de56b89abf`, Blood 0.0.23
  (`5451f8f8`), release build, Clang 19.1.5 available. No custom CPU flags.
* Flecs 4.2.0 and EnTT 3.15.0 with MSVC 19.51.36260, `/O2 /DNDEBUG`.
  Bevy ECS 0.18.1 with Rust 1.99.1, Cargo release, one codegen unit.
  Python 3.13.5 for the runner. The [clients and pins](../reference/README.md)
  document component layouts, optional features and build flags.

## Reproduce

From the repository root in an x64 Native Tools prompt, follow the
[toolchain requirements](../reference/README.md) and run the following.

```sh
blood build movement.main --release -o target/becs-movement.exe
python benchmarks/reference/run.py 100000 120 --build --repeat 9 --becs target/becs-movement.exe --csv
python benchmarks/reference/run.py 1000000 120 --repeat 5 --becs target/becs-movement.exe --csv
```

Create `target` first on a clean checkout. Use a UTF-8 or ASCII file if
redirecting CSV output. Recheck all stored rows and recompute the statistics
without any compiler or network access.

```sh
python benchmarks/reference/summarize.py benchmarks/results/movement-100k.csv benchmarks/results/movement-1m.csv benchmarks/results/paired.csv
```

## Within becs

The separate [paired sample](paired.csv) compares the movement code at
`e9d4c9d` against the bounded integration loop in `3831a77`. Ten rounds at
100,000 entities and 120 steps alternated which binary ran first. Median
step time was 8.808 ms before and 1.609 ms after. The [scene bounds](../../examples/movement/README.md)
explain why the example can use wrapping addition without overflowing.
Build each revision in release mode, keep both executables and run the
following with the newer runner.

```sh
python benchmarks/reference/run.py 100000 120 --repeat 10 --baseline target/before.exe --becs target/after.exe --csv
```
