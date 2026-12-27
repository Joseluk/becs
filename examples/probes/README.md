# Query workloads

Build the probe and pass its path to the Python runner. Setup, validation and
output are outside the timed interval. The executable checks its totals and
the Python model verifies them independently before emitting CSV rows.

```sh
blood build probes.main --release -o target/probes
python benchmarks/probes.py --becs target/probes --rounds 5
python benchmarks/probes.py --baseline target/before --becs target/probes --rounds 5
```

Append `.exe` to executable paths on Windows. The default is 131072 entities.
Use `--entities N` between 256 and 1048576, `--passes T` between 1 and
100000 and `--only NAME` for one workload. Each invocation starts a fresh
process per program and workload. Paired runs alternate which binary runs
first. Compare the median time per pass across rounds, with the same input,
toolchain, host and build flags.

| Name | One timed pass |
|---|---|
| changed | Overwrite one record, advance a cursor and read the changed rows in batches. |
| added | Remove and re-add one record, advance a cursor and read newly added rows. |
| sparse | Toggle a tag on one entity and count the intersection of a dense component and a sparse tag held by every 128th entity. |
| pairs | Toggle a link to a fixed target and count sources with the link and a dense component. Every 128th entity keeps its link. |
| ordered | Remove and re-add a value among 16 layouts and collect all matching handles in ascending slot order. |
| empty | Toggle one record, then count a dense component with one populated table and N / 128 empty matching tables. |

The ordered probe additionally compares the entire last vector to the
original identity sequence. Each scenario includes the edits necessary to
change its result or the state it reads. No pass rebuilds the query.

## Density and allocation costs

The [density probe](density.blood) uses one thread, 65536 entities or
sources and 64 ticks. It varies one input at a time. Run the entire matrix
from the repository root with Blood 0.0.23.

```sh
mkdir -p target
blood build probes.density.main --release -o target/density
python benchmarks/density.py --becs target/density --rounds 2
```

For `sparse`, one entity in three keeps a stamp. A sliding two-residue
window in the score pool has period 4, 16, 64, 256 or 1024. The live score
fraction is therefore 50% down to about 0.2%. Each tick removes the first
residue, inserts the next and updates scores that also have a stamp.
For `links`, every target has 8, 32, 64, 128 or 1024 incoming sources at
the end of each tick. One eighth of the sources move to the next target.
The two traversal directions read the opposite endpoint's key. Both
counts and weighted sums must agree. Each executable verifies final values.
The [runner](../../benchmarks/density.py) independently models the visit
count and sum across all ticks and refuses an unexpected result.

To compare revisions, compile the same probe against both cores. These
commands copy only the older package from Git. Use a fresh output directory.
On Windows append `.exe` to the executable paths.

```sh
mkdir -p target/older/examples/probes
git archive a7a36bd pkg/becs workspace.blood | tar -xf - -C target/older
cp examples/probes/package.blood examples/probes/density.blood target/older/examples/probes/
(cd target/older && blood build probes.density.main --release -o ../density-before)
python benchmarks/density.py --baseline target/density-before --becs target/density --rounds 8 --csv target/density.csv
python benchmarks/density.py --check target/density.csv
```

Each case starts a fresh process for each build and alternates their
order across paired rounds. Timings are milliseconds, with setup separate.
Build and run MiB are differences in Blood's cumulative heap byte counter.
They include buffer growth and do not estimate the live heap. The allocation
count covers the timed ticks. Peak MiB is the process high-water resident
set observed before final verification, including runtime and setup. The
CSV uses zero when the host does not supply a peak. Memory use depends on
the allocator and the observed peak can include temporary buffers.

## Checkpoint compatibility

The [v1 trace check](../../docs/checkpoints.md#high-churn-replay-across-builds)
generates the same 384 checkpoint images on native and WASI hosts. Use
the verifier to consume its binary output.

## Large world and clear

The [desktop scale probe](scale.blood) stores a million source entities,
a shared target and a million exclusive links. It checks the byte count
against the format, compares the full image after loading, traverses every
incoming link and verifies the sum and query count. After clearing, it
checks the old handle is dead and the lowest slot is reused with the next
generation. The fourth output field times only the clear operation.

```sh
blood run probes.scale.main --release
blood build probes.scale.main --release -o target/scale
python benchmarks/clear.py --baseline target/before --becs target/scale --rounds 6
```

The first three fields are `1000000 44000088 500000500000`. The process
needs room for the live world and several tens of megabytes of checkpoint
data. Use the smaller in-suite fixture on memory-constrained hosts.

The [paired measurements](../../benchmarks/results/clear-paired.csv) use
the [shared Windows machine and compilers](../../benchmarks/results/975b178/README.md#conditions-and-reproduction)
on 27 December 2026. Save a release executable from `1bd2dc7` as the
baseline. The candidate uses the bulk clear path introduced with this data.
Across six alternating pairs the medians were 31.969 ms before and 4.727 ms
after. Both runs use default coalesced cleanup, with no removal log enabled.
