# Storage inspection and reclamation

World storage normally keeps a high-water capacity to reuse on later frames.
Choose a maintenance point explicitly, for example after unloading a part of a
simulation. Both operations require exclusive access to the world.

| Call | Effect |
|---|---|
| `world.stats()` | Count live and issued slots, registrations, occupied and empty table storage, sparse pages, edge slots and plans. Time depends on tables, columns and pools. |
| `world.trim_empty()` | Release empty table column descriptors, empty row and value buffers, unused sparse pages and vacant pools' storage. A fully empty graph can release all its edge storage. |
| `world.compact()` | Also fit allocated dense and sparse arrays to their current lengths, drop transition caches, and repack the graph while preserving both adjacency orders. |

Slot generations and free-list order survive either operation. Prepared layouts,
queries, component and relation keys, change cursors and packed ordering remain
valid. Empty table IDs and signatures stay in the world so a future refill uses
the same position in a query. Reusing an emptied layout reconstructs its
columns. The first use of a discarded transition rebuilds its cache entry.

Compaction is synchronous and may temporarily hold old and new storage. Graph
compaction uses the same canonical edge order as portable checkpoints. The
time and scratch space depend on connected slots and live edges. Prefer `trim_empty` when you only
want to release empty tables. Schema cardinality and slot history still matter.
Unbounded registration of unique schemas can consume unbounded memory.

## Reproduce the census

```sh
blood run probes.memory.main --release
```

The [probe](../examples/probes/memory.blood) creates 131072 entities and
one target across 64 prepared layouts, with eight words per dense record
and two more words on a subset of entities. It removes 15 of every 16
entities, trims and compacts, then repopulates using the original layouts.
It checks surviving records, query results, stale handles and target links.

| Stage | Live entities | Payload words | Reserved words | Table columns | Edge slots |
|---|---:|---:|---:|---:|---:|
| Full | 131073 | 1223338 | 1310720 | 128 | 131072 |
| After removal | 8193 | 76458 | 1310720 | 128 | 131072 |
| After trim | 8193 | 76458 | 327680 | 8 | 131072 |
| After compact | 8193 | 76458 | 76458 | 8 | 8192 |
| Refilled | 131073 | 1223338 | 1310720 | 128 | 131072 |

These are container counts observed with Blood 0.0.23 on Windows x86-64.
Each payload word is eight bytes. `word_capacity` covers the component value
arrays only. Row headers, version stamps, maps, index pages, the allocator,
the executable and any retained snapshots contribute separately to process
memory. The probe makes no claim about memory returned to the operating system.
