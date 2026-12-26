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
