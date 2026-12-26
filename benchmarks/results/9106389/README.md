# Checked workloads after storage and access changes

[Revision 9106389](https://github.com/Joseluk/becs/commit/9106389986a4fe936e80e72d9763f550538fb138),
27 December 2026 in Madrid. Same Windows x86-64 host, toolchains and
[procedure as 975b178](../975b178/README.md#conditions-and-reproduction).
The CPU was shared. Point readings at the start of sparse churn, retargeting
and fragmented queries were 80%, 88% and 65%. No samples were excluded.

Each entry below is the median of the **sum of edits and steps** in a fresh
process, in milliseconds over 120 ticks. Setup, checks and output are outside
this number. There were eight rounds per mixed scene, nine for movement at
100,000 and five for movement at one million. The mixed clients rotate the
starting program. The movement program order stays fixed.

| Scene | Entities | Flecs | EnTT | Bevy ECS | becs |
|---|---:|---:|---:|---:|---:|
| [Movement](movement-100k.csv) | 100,000 | 3.196 | 14.687 | 1.604 | 1.155 |
| [Movement](movement-1m.csv) | 1,000,000 | 34.144 | 161.216 | 18.606 | 13.199 |
| [Fragmented](fragmented.csv) | 100,000 | 1.440 | 18.769 | 2.179 | 0.847 |
| [Sparse](sparse.csv) | 100,000 | 299.882 | 59.093 | 211.554 | 91.970 |
| [Relations](relations.csv) | 100,000 | 305.731 | 203.266 | 405.070 | 282.903 |

The results favor becs on these dense loops and EnTT on the two mutation
workloads. In the relation client EnTT maintains an application-side
reverse index, including its maintenance cost. It uses swap removal.
becs preserves link insertion order. See the [complete scene definitions
and storage choices](../../workloads/README.md) before comparing.

Setup costs can outweigh steady-state differences. In the fragmented scene
becs took a median 34.478 ms to build and EnTT took 6.676 ms. In the
million-entity movement scene setup was 44.971 ms for becs, 35.837 ms for
EnTT, 39.797 ms for Bevy and 89.036 ms for Flecs.

## Paired query probes

[Eight alternating rounds](queries.csv) compare the same executable source
built against the `03f0b3f` baseline and `9106389`. Each probe uses 131072
entities. Units are median microseconds per pass. The [probe definitions](../../../examples/probes/README.md)
specify what each pass changes and validates.

| Operation | Baseline | Candidate |
|---|---:|---:|
| One changed row | 995.214 | 1.952 |
| One re-added row | 953.595 | 1.670 |
| Sparse count | 1973.084 | 0.220 |
| Target count | 936.872 | 0.493 |
| Canonical collection | 2516.378 | 373.753 |
| Count with 1024 empty tables | 0.729 | 0.040 |

The count probes can answer from maintained sizes. They do not measure
the cost of visiting every member. Workloads, compiler versions, host
activity and memory layout all affect the results.

## Verify or repeat

```sh
python benchmarks/report.py benchmarks/results/9106389
```

This checks all 248 rows and recomputes setup, edit, step and combined
medians and ranges. Use the same [commands](../975b178/README.md#conditions-and-reproduction)
with the candidate binaries built from `9106389` to collect a new run.
The two earlier series are retained for context. Compare revisions using
paired runs on your host, since machine load differs across series.
