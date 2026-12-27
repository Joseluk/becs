# Sparse edits and ordered retargeting

Both high-churn scenes took less time with becs in every one of the
**32 rounds per scene** against EnTT at 100,000 entities. The same was
true of the separate alternating pairs against the previous becs build.
This comparison covers two complete series on one shared Windows machine.
The [scene definitions](../../workloads/README.md#scene-definitions)
specify exactly what each client does.

## Four libraries

Times are milliseconds over 120 ticks on one thread. Each total is the
median of per-process edits plus steps. Setup, verification and output
are separate. The first series supplies the [README figures](../../../README.md#benchmarks).
Every link in the table leads to the raw rows.

| Scene | Rounds | Flecs | EnTT | Bevy ECS | becs |
|---|---:|---:|---:|---:|---:|
| [Movement, 100k](movement-100k.csv) | 9 | 3.144 | 18.286 | 1.957 | **1.301** |
| [Movement, 1M](movement-1m.csv) | 5 | 39.186 | 325.858 | 27.139 | **16.461** |
| [128 archetypes](fragmented.csv) | 8 | 1.188 | 19.473 | 2.580 | **1.084** |
| [Sparse churn](sparse.csv) | 16 | 231.377 | 60.583 | 177.038 | **48.715** |
| [Retargeting](relations.csv) | 16 | 299.775 | 209.665 | 405.491 | **153.871** |

Repeating the series with the **same executables** gave the following medians.

| Scene | Rounds | Flecs | EnTT | Bevy ECS | becs |
|---|---:|---:|---:|---:|---:|
| [Movement, 100k](repeat/movement-100k.csv) | 9 | 2.689 | 15.755 | 1.837 | **1.082** |
| [Movement, 1M](repeat/movement-1m.csv) | 5 | 28.095 | 156.687 | 17.203 | **12.534** |
| [128 archetypes](repeat/fragmented.csv) | 8 | 0.912 | 16.953 | 1.834 | **0.866** |
| [Sparse churn](repeat/sparse.csv) | 16 | 201.140 | 58.785 | 147.894 | **39.717** |
| [Retargeting](repeat/relations.csv) | 16 | 257.922 | 190.838 | 363.433 | **125.347** |

Absolute times moved considerably. In the first million-entity movement
series, becs ranged from 14.005 to 63.394 ms. For 128 archetypes, becs and
Flecs each won four rounds in the first series. Flecs had the lower median
including setup there, 25.599 ms against 33.923 ms for becs.

## Where the difference comes from

The following phase medians use the first four-library series. Medians of
separate columns need not sum to the median of the per-run total.

| Scene | Client | Setup | Edits | Steps | Edits + steps |
|---|---|---:|---:|---:|---:|
| Sparse churn | EnTT | 2.033 | 58.437 | **2.272** | 60.583 |
| Sparse churn | becs | 3.790 | **44.828** | 3.888 | **48.715** |
| Retargeting | EnTT | 5.824 | 54.208 | 155.464 | 209.665 |
| Retargeting | becs | 10.854 | **48.701** | **105.579** | **153.871** |

* **Sparse churn** performs 4,166,667 insertions and removals and updates
  333,344 matches. After updating membership, becs borrows one pool for
  the packed edit, index repair and version stamps. A join skips a failed
  membership test at a run boundary. Isolated hits still require one
  callback each. EnTT had the faster query step in both series.
* **Retargeting** changes one eighth of the sources per tick, deletes a
  destination and visits 11,172,656 surviving links in each direction
  across the run. A single outgoing link can carry its target in the
  endpoint index. Busy incoming lists use [ordered blocks](../../../docs/relations.md#reading-busy-targets).
  The EnTT client maintains its own contiguous reverse index and uses swap
  removal. Both clients pay for index maintenance. Only becs promises
  insertion order in this comparison. The scalar model checks membership
  and values. [Separate tests](../../../pkg/becs/relation/sources_tests.blood)
  verify exact order, recycling and checkpoint recovery.

## Paired builds

A separate experiment alternates the old and new becs executables. The
first figure plots all 16 pairs per scene. Horizontal positions are pair
numbers. The two vertical scales start at zero and differ by scene.

<picture>
  <source media="(max-width: 600px)" srcset="../../../assets/speed-churn-small.svg">
  <img src="../../../assets/speed-churn.svg" width="830" alt="Sixteen pairs. Median time fell 39.3% for sparse churn and 45.3% for retargeting.">
</picture>

| Series | Scene | Before | After | Change in median | Lower time |
|---|---|---:|---:|---:|---:|
| First | [Sparse churn](paired/sparse.csv) | 80.764 | 49.048 | −39.27% | 16/16 |
| Repeat | [Sparse churn](repeat/paired/sparse.csv) | 66.209 | 45.449 | −31.35% | 16/16 |
| First | [Retargeting](paired/relations.csv) | 242.756 | 132.899 | −45.25% | 16/16 |
| Repeat | [Retargeting](repeat/paired/relations.csv) | 238.632 | 118.309 | −50.42% | 16/16 |

Other paths varied in both directions. The original eight pairs showed
a 5.51% increase in [million-entity movement](paired/movement-1m.csv)
and a 3.81% decrease in [fragmented queries](paired/fragmented.csv).
The repeat showed increases of 2.66% and 12.71%. Across 24 additional
movement pairs per series, the million-entity medians differed by
[−1.70%](extended/movement-1m.csv) and [−0.23%](repeat/extended/movement-1m.csv).
These controls do not establish a general movement speedup.

The [short query probes](queries.csv) include early capacity growth. For
example, toggling a many-link and counting sources took 0.588 and 0.806
microseconds per pass before and after over 64 passes. The [longer
probe](extended/queries.csv) measured 0.041 and 0.041 over 65,536 passes.
The [repeat](repeat/extended/queries.csv) measured 0.033 and 0.036.
These count operations can use maintained sizes. They do not enumerate
the sources as the retargeting scene does.

## Changing the size and density

Each additional size uses eight rounds. These columns show the first
series with the repeat in parentheses. The [small](repeat/small/) and
[large](repeat/large/) repeats include all four clients.

| Scene | Entities | Ticks | EnTT | becs |
|---|---:|---:|---:|---:|
| [Sparse churn](small/sparse.csv) | 1,025 | 145 | 0.791 (0.714) | 0.659 (0.417) |
| [Retargeting](small/relations.csv) | 1,025 | 145 | 1.838 (1.660) | 1.437 (1.425) |
| [Sparse churn](large/sparse.csv) | 1,000,000 | 30 | 151.429 (149.350) | 144.837 (104.117) |
| [Retargeting](large/relations.csv) | 1,000,000 | 30 | 1162.465 (650.974) | 581.428 (469.495) |

The million-entity sparse case split four rounds each in the first series.
Including setup, EnTT had the lower median there, 168.978 ms against
176.152 ms. In the repeat, becs had the lower execution time in eight
rounds. The different tick counts make direct cross-size totals misleading.

The [density probe](../../../examples/probes/README.md#density-and-allocation-costs)
uses a different scene at 65,536 entities. It varies the fraction of scores
and the number of sources per target. The following are medians from
[density.csv](density.csv). See also the [repeat](repeat/density.csv).

| Case | Before, ms | After, ms | Before peak, MiB | After peak, MiB |
|---|---:|---:|---:|---:|
| Score period 4 | 37.560 | 27.498 | 9.758 | 9.775 |
| Score period 1024 | 0.241 | 0.186 | 8.262 | 8.262 |
| 8 sources per target | 78.209 | 64.873 | 16.812 | 16.854 |
| 64 sources per target | 88.804 | 50.964 | 16.227 | 17.889 |
| 128 sources per target | 89.676 | 43.839 | 16.656 | 17.479 |
| 1024 sources per target | 96.608 | 52.506 | 17.146 | 17.674 |

The packed link cases added three allocations during the run, 2.109 MiB
of cumulative heap traffic in this fixture. The small link cases needed
none. At score period 1024 both builds made five allocations. The other
sparse periods needed none during the ticks. Peak resident memory includes
the executable and temporary buffers. Allocation volume and peak memory
describe different costs.

## Conditions and reproduction

* Measured 27 December 2026 on Windows 11 Pro x86-64 build 26300,
  Ryzen 7 9800X3D. The host was shared. Point readings of total CPU usage
  at the start of the two collections were 37% and 48%. No affinity,
  isolated window or frequency control. All rounds are included.
* Baseline `a7a36bdf307bbe9bd1c14edaec7ce54161b853e0`, candidate
  `4686d02f8e9c335dc3ab11a1bf9df1d5f054f030`. The clients and input
  definitions for the four libraries are unchanged between those revisions.
  Both density binaries use the new probe with the respective core.
* Blood 0.0.23 (`5451f8f8`) release, Clang 19.1.5, Python 3.13.5.
  MSVC 19.51.36260 built Flecs 4.2.0 and EnTT 3.15.0 with
  `/O2 /DNDEBUG`. Bevy ECS 0.18.1 used Rust 1.99.1 and the locked
  Cargo release profile. See the [toolchain and pins](../../reference/README.md).
* Fresh processes run sequentially. The mixed runner rotates all four
  clients. Movement keeps Flecs, EnTT, Bevy ECS, becs order. Every paired
  comparison alternates the starting build. The first collection had
  712 samples, followed by 240 longer checks to investigate variability
  in movement and short queries. The repeat ran the complete 952-sample
  matrix again. The figure uses the first collection throughout.

Recheck the 1,904 recorded rows, including round order, model summaries
and phase timings, without compiling anything.

```sh
python benchmarks/series.py --check benchmarks/results/4686d02
python benchmarks/series.py --check benchmarks/results/4686d02/repeat
python tools/charts.py --check
```

To collect another series, use the repository root with the runner from
this checkout. The following commands use a POSIX shell and a fresh output
directory. On Windows use the x64 Native Tools environment and append
`.exe` to the four executable names in the build loop. The external
[workloads](../../workloads/README.md) use the same reference toolchains.
Build sequentially to avoid competing for the compiler cache.

```sh
python benchmarks/reference/run.py 1025 7 --repeat 1 --build
python benchmarks/workloads/run.py sparse 1025 145 --repeat 1 --build
mkdir -p target/comparison/before target/comparison/after
git archive a7a36bd workspace.blood pkg examples | tar -xf - -C target/comparison/before
git archive 4686d02 workspace.blood pkg examples | tar -xf - -C target/comparison/after
cp target/comparison/after/examples/probes/density.blood target/comparison/before/examples/probes/
for build in before after; do
  (cd "target/comparison/$build" &&
    blood build movement.main --release -o movement &&
    blood build workloads.main --release -o workloads &&
    blood build probes.main --release -o probes &&
    blood build probes.density.main --release -o density) || exit 1
done
python benchmarks/series.py --baseline target/comparison/before --becs target/comparison/after --out target/comparison/run
```

The live runners check complete mixed-workload outputs before writing
summaries. The offline audit recomputes the expected trace digests and
checks the recorded summaries. It cannot reconstruct process scheduling
or recover unsaved output from a previous run.
