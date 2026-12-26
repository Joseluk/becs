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
