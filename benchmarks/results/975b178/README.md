# Four ECS clients and six query probes

Measured on 27 December 2026 in Madrid, at
[`975b178`](https://github.com/Joseluk/becs/commit/975b178644948866b1fb6cfa3fdb8218e19e87d4).
These are the medians of **edit time plus step time per run**, in milliseconds
for all 120 ticks. Setup is separate. All clients passed the [movement
checks](../../reference/README.md) and the [mixed-workload model](../../workloads/README.md).

| Workload | N | Rounds | Flecs | EnTT | Bevy ECS | becs |
|---|---:|---:|---:|---:|---:|---:|
| [Movement](movement-100k.csv) | 100,000 | 9 | 3.085 | 13.369 | 1.512 | 1.080 |
| [Movement](movement-1m.csv) | 1,000,000 | 5 | 31.492 | 137.673 | 17.732 | 12.057 |
| [Fragmented tables](fragmented.csv) | 100,000 | 8 | 1.732 | 17.058 | 1.611 | 0.835 |
| [Sparse churn](sparse.csv) | 100,000 | 8 | 249.155 | 56.621 | 172.618 | 104.779 |
| [Retarget and traverse](relations.csv) | 100,000 | 8 | 315.019 | 203.196 | 473.282 | 362.466 |

On this host the dense loops favored becs. EnTT had the lowest median for
both kinds of churn and the lowest setup median in all five cases.
For example, the fragmented workload took 37.626 ms to set up in becs and
6.315 ms in EnTT. For sparse churn in becs the median edit time was
98.997 ms and the median step time was 5.806 ms. For relationships they
were 70.623 and 291.843 ms. Medians of separate columns need not sum to
the median of per-run totals. The [full report](../../report.py) computes
all columns, including minima and maxima, from the raw rows.

## Paired query measurements

The [query probes](../../../examples/probes/README.md) exercise the same
public calls before and after the planner changes. Each round tests both
executables, alternating which runs first. The baseline is `03f0b3f`, the
first commit containing the probes on the `beb022b` core. The candidate
is `975b178`. The inputs are 131072 entities and the default pass counts.
Units are microseconds per pass, taking the median across [eight rounds](queries.csv).

| Probe | Baseline | Candidate |
|---|---:|---:|
| One changed row | 914.018 | 1.620 |
| One re-added row | 884.359 | 1.591 |
| Count a sparse tag | 1839.384 | 0.208 |
| Count sources of a target | 846.179 | 0.496 |
| Collect in ascending slot order | 2533.972 | 359.194 |
| Count with 1024 empty tables | 0.678 | 0.039 |

A count can use a stored cardinality when all table conditions hold and
the index describes precisely the result. It does not enumerate those
records. The sparse and relationship workloads above include traversal
and mutation. Their timings measure different operations.

## Conditions and reproduction

Windows 11 Pro x86-64 build 26300, Ryzen 7 9800X3D, Blood 0.0.23
(`5451f8f8`) in release mode, Clang 19.1.5, Python 3.13.5. MSVC
19.51.36260 built the pinned Flecs 4.2.0 and EnTT 3.15.0 clients with
`/O2 /DNDEBUG`. Rust 1.99.1 built Bevy ECS 0.18.1 in Cargo release mode.
The machine was shared and busy. Point samples of total CPU usage at
the start of the sparse, relation and fragmented sets were 84%, 94%
and 49%. No samples were removed. The first client rotates for mixed
workloads. The movement runner keeps a fixed order. Each run starts a
new process. No speed claim extends to other scenes, hosts or compilers.

A [second complete series](repeat) uses the same executables, sizes and order.
The CPU readings for its three mixed workloads were 62%, 59% and 87%.
For example, the median for becs relationships was 276.146 ms on the repeat
compared with 362.466 ms on the first run. Keep both series when assessing
host noise. Use `python benchmarks/report.py benchmarks/results/975b178/repeat`
for the second set of 248 samples.

Recalculate all 248 recorded samples without network or build tools.

```sh
python benchmarks/report.py benchmarks/results/975b178
```

To collect another series, build each executable on the same host as
specified by the [movement](../../reference/README.md) and
[workload](../../workloads/README.md) runners. Use `--build` the first
time for each runner. The commands below assume these binaries exist,
including a saved baseline probe executable and a fresh `target/results`
directory. Redirect CSV as UTF-8 or ASCII.

```sh
python benchmarks/reference/run.py 100000 120 --repeat 9 --becs target/movement --csv > target/results/movement-100k.csv
python benchmarks/reference/run.py 1000000 120 --repeat 5 --becs target/movement --csv > target/results/movement-1m.csv
python benchmarks/workloads/run.py sparse 100000 120 --repeat 8 --becs target/workloads --csv target/results/sparse.csv
python benchmarks/workloads/run.py relations 100000 120 --repeat 8 --becs target/workloads --csv target/results/relations.csv
python benchmarks/workloads/run.py fragmented 100000 120 --repeat 8 --becs target/workloads --csv target/results/fragmented.csv
python benchmarks/probes.py --baseline target/before --becs target/probes --rounds 8 > target/results/queries.csv
python benchmarks/report.py target/results
```
